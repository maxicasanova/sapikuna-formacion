"""Reglas de actividades y entregas. Spec: docs/specs/actividades-y-notificaciones.md."""
import logging
from collections import defaultdict

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, ProtectedError, Q, Sum
from django.template.loader import render_to_string
from django.utils import timezone

from archivos.models import Archivo
from archivos.services import subir_archivo_de_entrega
from campus.services import inscripta_confirmada
from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email
from inscripciones.models import Inscripcion
from notificaciones.services import equipo_con_permiso, notificar

from .models import Actividad, ArchivoEntrega, Entrega

logger = logging.getLogger(__name__)

PERMISO = "campus.puede_gestionar_campus"
MAXIMO_ARCHIVOS = 10
MAXIMO_BYTES_POR_ALUMNA = 500 * 1024 * 1024


def nombre_de(usuario):
    """Nombre para mostrar en avisos y emails que lee otra persona, en un solo
    renglón: con saltos de línea se podría armar un párrafo falso en el email."""
    return " ".join(usuario.get_full_name().split()) or usuario.email


def _no_encontrada():
    return ErrorDeNegocio("No encontramos esa actividad.", code="no_encontrado", status_code=404)


def _encolar(asunto, plantilla, contexto, destinatarios, responder_a=None):
    cuerpo = render_to_string(f"emails/{plantilla}.txt", contexto)

    def encolar():
        try:
            enviar_email.delay(asunto, cuerpo, destinatarios, responder_a)
        except Exception:
            logger.exception("No se pudo encolar el email %r", asunto)

    transaction.on_commit(encolar, robust=True)


def _visibles(hoy):
    """Publicadas y con el módulo ya habilitado (igual que el material)."""
    return Actividad.objects.filter(publicada=True).filter(
        Q(modulo__disponible_desde__isnull=True) | Q(modulo__disponible_desde__lte=hoy)
    )


# ── Escuela: actividades ──────────────────────────────────────────────────────


def actividades_de_la_escuela():
    return Actividad.objects.select_related("modulo").annotate(
        total_entregas=Count("entregas"),
        por_corregir=Count("entregas", filter=Q(entregas__estado=Entrega.Estado.ENTREGADA)),
    )


def actualizar_actividad(actividad, datos):
    """Con la fila bloqueada y guardando solo lo que cambió: dos ediciones a la
    vez (o una edición y la tarea diaria) no anuncian dos veces."""
    with transaction.atomic():
        actividad = Actividad.objects.select_for_update().get(pk=actividad.pk)
        for campo, valor in datos.items():
            setattr(actividad, campo, valor)
        if datos:
            actividad.save(update_fields=list(datos))
        anunciar_actividades(solo=actividad)
    return actividad


def anunciar_actividades(solo=None, modulo=None, hoy=None):
    """Avisa en la campanita las actividades que las alumnas ya pueden ver y
    todavía no se anunciaron. Corre al guardar una, al
    guardar su módulo y una vez por día (las de módulos que se habilitan ese día). Cada una se anuncia una sola vez."""
    hoy = hoy or timezone.localdate()
    with transaction.atomic():
        pendientes = _visibles(hoy).filter(anunciada_en__isnull=True)
        if solo is not None:
            pendientes = pendientes.filter(pk=solo.pk)
        if modulo is not None:
            pendientes = pendientes.filter(modulo=modulo)
        pendientes = list(
            pendientes.select_related("modulo__edicion").order_by("id").select_for_update(of=("self",), skip_locked=True)
        )
        for actividad in pendientes:
            edicion = actividad.modulo.edicion
            if edicion.fecha_fin >= hoy:
                alumnas = Inscripcion.objects.filter(
                    edicion=edicion, estado=Inscripcion.Estado.CONFIRMADA
                ).values_list("alumna_id", flat=True)
                limite = f"Para entregar hasta el {actividad.fecha_limite:%d/%m/%Y}." if actividad.fecha_limite else ""
                notificar(alumnas, f"Actividad nueva: {actividad.titulo}", f"/mi-formacion/{edicion.pk}", limite)
            actividad.anunciada_en = timezone.now()
            actividad.save(update_fields=["anunciada_en"])
    return len(pendientes)


def borrar_actividad(actividad):
    try:
        with transaction.atomic():
            actividad.delete()
    except (ProtectedError, IntegrityError):  # IntegrityError: entregaron justo mientras se borraba
        raise ErrorDeNegocio(
            "Esta actividad ya tiene entregas. Ocultala en vez de borrarla.", code="actividad_con_entregas"
        )


def entregas_de(actividad):
    """(entregas, alumnas confirmadas que todavía no entregaron)."""
    entregas = list(
        actividad.entregas.select_related("actividad", "alumna", "corregida_por").prefetch_related("archivos__archivo")
    )
    faltan = [
        i.alumna
        for i in Inscripcion.objects.filter(
            edicion_id=actividad.modulo.edicion_id, estado=Inscripcion.Estado.CONFIRMADA
        )
        .exclude(alumna_id__in=[e.alumna_id for e in entregas])
        .select_related("alumna")
        .order_by("alumna__first_name", "alumna__last_name", "alumna_id")
    ]
    return entregas, faltan


# ── Alumna ────────────────────────────────────────────────────────────────────


def _para(alumna, hoy):
    return Actividad.objects.filter(
        Q(pk__in=_visibles(hoy).values("pk")) | Q(pk__in=Entrega.objects.filter(alumna=alumna).values("actividad_id"))
    )


def actividades_para_alumna(alumna, edicion_id, hoy=None):
    """[(actividad, su entrega o None)] de una cohorte donde está confirmada."""
    if not inscripta_confirmada(alumna, edicion_id):
        raise _no_encontrada()
    # Lo que ya entregó lo sigue viendo aunque después se oculte: ahí está su devolución.
    actividades = list(
        _para(alumna, hoy or timezone.localdate()).filter(modulo__edicion_id=edicion_id).select_related("modulo")
    )
    propias = {
        e.actividad_id: e
        for e in Entrega.objects.filter(alumna=alumna, actividad__in=actividades)
        .select_related("actividad")
        .prefetch_related("archivos__archivo")
    }
    return [(a, propias.get(a.pk)) for a in actividades]


def subir_archivo(alumna, subido):
    """Guarda un archivo todavía sin entregar (si no se entrega, la limpieza
    diaria lo borra)."""
    if not Inscripcion.objects.filter(alumna=alumna, estado=Inscripcion.Estado.CONFIRMADA).exists():
        raise ErrorDeNegocio(
            "Solo las inscriptas confirmadas pueden subir archivos.", code="sin_inscripcion", status_code=403
        )
    usado = (
        Archivo.objects.filter(subido_por=alumna, tipo=Archivo.Tipo.ENTREGA).aggregate(t=Sum("tamanio_bytes"))["t"] or 0
    )
    if usado >= MAXIMO_BYTES_POR_ALUMNA:
        raise ErrorDeNegocio(
            "Llegaste al máximo de archivos. Escribile a la escuela.", code="cuota_de_archivos"
        )
    return subir_archivo_de_entrega(subido, alumna)


def entregar(alumna, actividad_id, *, comentario="", archivos=(), ahora=None):
    """Crea la entrega o reemplaza la versión anterior."""
    ahora = ahora or timezone.now()
    archivos = list(dict.fromkeys(archivos))
    comentario = comentario.strip()
    if not archivos and not comentario:
        raise ErrorDeNegocio("Sumá una foto, un PDF o un comentario.", code="entrega_vacia", status_code=400)
    if len(archivos) > MAXIMO_ARCHIVOS:
        raise ErrorDeNegocio(f"Podés sumar hasta {MAXIMO_ARCHIVOS} archivos.", code="demasiados_archivos", status_code=400)

    with transaction.atomic():
        actividad = (
            _para(alumna, timezone.localdate(ahora))
            .select_related("modulo__edicion")
            # Que no la borren mientras se entrega.
            .select_for_update(of=("self",), no_key=True)
            .filter(pk=actividad_id)
            .first()
        )
        if actividad is None or not inscripta_confirmada(alumna, actividad.modulo.edicion_id):
            raise _no_encontrada()

        entrega, nueva = Entrega.objects.get_or_create(
            actividad=actividad, alumna=alumna, defaults={"entregada_en": ahora, "para_termino_en": ahora}
        )
        entrega = Entrega.objects.select_for_update().get(pk=entrega.pk)
        if entrega.estado == Entrega.Estado.APROBADA:
            raise ErrorDeNegocio("Esta actividad ya está aprobada.", code="entrega_aprobada")

        avisar = nueva or entrega.estado == Entrega.Estado.REHACER

        # Solo archivos que subió ella y que no son parte de otra entrega.
        validos = {
            a.pk: a
            for a in Archivo.objects.select_for_update(of=("self",))
            .filter(pk__in=archivos, tipo=Archivo.Tipo.ENTREGA, subido_por=alumna)
            .exclude(pk__in=ArchivoEntrega.objects.exclude(entrega=entrega).values("archivo_id"))
        }
        if len(validos) != len(archivos):
            raise ErrorDeNegocio(
                "Alguno de los archivos ya no está disponible. Volvé a subirlo.", code="archivo_no_disponible", status_code=400
            )
        entrega.archivos.exclude(archivo_id__in=archivos).delete()
        for orden, pk in enumerate(archivos):
            ArchivoEntrega.objects.update_or_create(archivo=validos[pk], defaults={"entrega": entrega, "orden": orden})

        entrega.comentario = comentario
        entrega.estado = Entrega.Estado.ENTREGADA
        entrega.entregada_en = ahora
        if entrega.corregida_en is None:
            entrega.para_termino_en = ahora
        entrega.resumida_en = None
        entrega.save()

        # Un retoque antes de la corrección no vuelve a avisar.
        if avisar:
            notificar(
                equipo_con_permiso(PERMISO),
                f"{nombre_de(alumna)} {'entregó' if nueva else 'volvió a entregar'}: {actividad.titulo}",
                f"/panel/actividades/{actividad.pk}",
                str(actividad.modulo),
            )
    return entrega


# ── Corrección ────────────────────────────────────────────────────────────────


def corregir(entrega, usuario, *, estado, devolucion, version):
    """`version`: el entregada_en que la escuela tenía en pantalla. Si la alumna
    volvió a entregar mientras tanto, no se corrige una versión que ya no está."""
    devolucion = devolucion.strip()
    if estado == Entrega.Estado.REHACER and not devolucion:
        raise ErrorDeNegocio(
            "Contale qué tiene que rehacer.", code="devolucion_requerida", status_code=400
        )
    with transaction.atomic():
        entrega = (
            Entrega.objects.select_for_update(of=("self",))
            .select_related("actividad__modulo__edicion__curso__escuela", "alumna")
            .get(pk=entrega.pk)
        )
        if entrega.entregada_en != version:
            raise ErrorDeNegocio(
                "La alumna volvió a entregar mientras la corregías. Mirá la versión nueva.", code="entrega_cambio"
            )
        if entrega.estado == estado and entrega.devolucion == devolucion:
            return entrega  # doble clic: no se avisa dos veces
        entrega.estado = estado
        entrega.devolucion = devolucion
        entrega.corregida_en = timezone.now()
        entrega.corregida_por = usuario
        entrega.save(update_fields=["estado", "devolucion", "corregida_en", "corregida_por"])

        edicion = entrega.actividad.modulo.edicion
        escuela = edicion.curso.escuela
        aprobada = estado == Entrega.Estado.APROBADA
        ruta = f"/mi-formacion/{edicion.pk}"
        notificar(
            [entrega.alumna],
            f"{'Aprobada' if aprobada else 'Para rehacer'}: {entrega.actividad.titulo}",
            ruta,
            devolucion,
        )
        _encolar(
            f"{escuela.nombre}: devolución de «{entrega.actividad.titulo}»",
            "devolucion_entrega",
            {
                "nombre": entrega.alumna.first_name or entrega.alumna.email,
                "actividad": entrega.actividad,
                "aprobada": aprobada,
                "devolucion": devolucion,
                "url": f"{settings.FRONTEND_URL}{ruta}",
                "escuela": escuela,
            },
            [entrega.alumna.email],
            escuela.email_contacto,
        )
    return entrega


def resumir_entregas():
    """Un email por escuela con las entregas sin corregir que todavía no se le
    contaron. Tarea diaria; correrla dos veces no repite el aviso."""
    with transaction.atomic():
        nuevas = list(
            Entrega.objects.filter(estado=Entrega.Estado.ENTREGADA, resumida_en__isnull=True)
            .select_related("actividad__modulo__edicion__curso__escuela", "alumna")
            .select_for_update(of=("self",), skip_locked=True)
        )
        por_escuela = defaultdict(lambda: defaultdict(list))
        for e in nuevas:
            por_escuela[e.actividad.modulo.edicion.curso.escuela][e.actividad].append(e)
        for escuela, por_actividad in por_escuela.items():
            total = sum(len(entregas) for entregas in por_actividad.values())
            _encolar(
                f"{escuela.nombre}: {total} {'entrega nueva' if total == 1 else 'entregas nuevas'} para corregir",
                "resumen_entregas",
                {
                    "actividades": [
                        {
                            "actividad": a,
                            "entregas": [{"nombre": nombre_de(e.alumna), "tarde": e.fuera_de_termino} for e in es],
                        }
                        for a, es in por_actividad.items()
                    ],
                    "url": f"{settings.FRONTEND_URL}/panel/actividades",
                    "escuela": escuela,
                },
                [escuela.email_contacto],
            )
        Entrega.objects.filter(pk__in=[e.pk for e in nuevas]).update(resumida_en=timezone.now())
    return len(nuevas)
