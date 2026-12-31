import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.template.loader import render_to_string
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email
from inscripciones.models import Inscripcion
from notificaciones.services import notificar

from .models import Clase, Material, Modulo

logger = logging.getLogger(__name__)

# Cambios de una clase que justifican avisar a las inscriptas.
CAMPOS_QUE_AVISAN = {"inicio", "duracion_minutos", "tipo", "lugar", "link_reunion", "cancelada"}


def _hora(momento):
    return timezone.localtime(momento).strftime("%d/%m/%Y a las %H:%M")


def inscripta_confirmada(alumna, edicion_id):
    return Inscripcion.objects.filter(
        alumna=alumna, edicion_id=edicion_id, estado=Inscripcion.Estado.CONFIRMADA
    ).exists()


def avisar_cambio_de_clase(clase, accion, antes=None):
    """Un email a cada inscripta confirmada de la cohorte, encolado al confirmar
    la transacción. accion: "nueva" | "cambio" | "cancelada" | "reprogramada"."""
    edicion = clase.edicion
    escuela = edicion.curso.escuela
    destinatarias = list(
        Inscripcion.objects.filter(edicion=edicion, estado=Inscripcion.Estado.CONFIRMADA)
        .select_related("alumna")
        .values_list("alumna__email", "alumna__first_name", "alumna_id")
    )
    asuntos = {
        "nueva": f"nueva clase: {clase.titulo}",
        "cambio": f"cambió una clase: {clase.titulo}",
        "cancelada": f"se suspendió una clase: {clase.titulo}",
        "reprogramada": f"vuelve una clase: {clase.titulo}",
    }
    contexto = {
        "clase": clase,
        "accion": accion,
        "cuando": _hora(clase.inicio),
        "cuando_antes": _hora(antes["inicio"]) if antes and antes.get("inicio") and _distinto("inicio", antes["inicio"], clase.inicio) else "",
        "edicion": edicion,
        "curso": edicion.curso,
        "escuela": escuela,
        "url": f"{settings.FRONTEND_URL}/mi-formacion/{edicion.pk}",
    }
    notificar(
        [alumna_id for _, _, alumna_id in destinatarias],
        asuntos[accion][:1].upper() + asuntos[accion][1:],
        f"/mi-formacion/{edicion.pk}",
        "" if accion == "cancelada" else f"{contexto['cuando']} (hora de Argentina)",
    )
    for email, nombre, _ in destinatarias:
        cuerpo = render_to_string("emails/cambio_calendario.txt", {**contexto, "nombre": nombre or email})
        asunto = f"{escuela.nombre}: {asuntos[accion]}"

        def encolar(asunto=asunto, cuerpo=cuerpo, email=email):
            try:
                enviar_email.delay(asunto, cuerpo, [email], escuela.email_contacto)
            except Exception:
                logger.exception("No se pudo encolar el aviso de cambio de clase %s", clase.pk)

        transaction.on_commit(encolar, robust=True)
    return len(destinatarias)


def _validar_modulo(datos, edicion):
    modulo = datos.get("modulo")
    if modulo is not None and modulo.edicion_id != edicion.pk:
        raise ErrorDeNegocio("El módulo es de otra cohorte.", code="modulo_otra_edicion", status_code=400)


def modulo_guardado(modulo):
    """Si al guardarlo se habilitó, se anuncian sus actividades en el momento."""
    from actividades.services import anunciar_actividades  # import circular

    anunciar_actividades(modulo=modulo)


def borrar_modulo(modulo):
    try:
        with transaction.atomic():
            modulo.delete()
    except (ProtectedError, IntegrityError):  # IntegrityError: entregaron justo mientras se borraba
        raise ErrorDeNegocio(
            "Este módulo tiene actividades con entregas de alumnas: no se puede borrar.", code="modulo_con_entregas"
        )


def crear_clase(datos, *, avisar=False):
    with transaction.atomic():
        _validar_modulo(datos, datos["edicion"])
        clase = Clase.objects.create(**datos)
        if avisar:
            avisar_cambio_de_clase(clase, "nueva")
    return clase


def _distinto(campo, antes, despues):
    if campo == "inicio":  # el panel trabaja al minuto
        return antes.replace(second=0, microsecond=0) != despues.replace(second=0, microsecond=0)
    return antes != despues


def actualizar_clase(clase, datos, *, avisar=True):
    """Guarda los cambios y, si cambió algo que afecta a las alumnas (día, hora,
    duración, modalidad, lugar, link de la reunión o suspensión), les avisa por email."""
    with transaction.atomic():
        clase = Clase.objects.select_for_update(of=("self",)).select_related("edicion__curso__escuela").get(pk=clase.pk)
        if "edicion" in datos and datos["edicion"] != clase.edicion:
            raise ErrorDeNegocio("Una clase no se puede mover a otra cohorte.", code="clase_otra_edicion")
        _validar_modulo(datos, clase.edicion)
        antes = {campo: getattr(clase, campo) for campo in CAMPOS_QUE_AVISAN}
        for campo, valor in datos.items():
            setattr(clase, campo, valor)
        clase.save()
        cambios = {campo for campo in CAMPOS_QUE_AVISAN if _distinto(campo, antes[campo], getattr(clase, campo))}
        enviados = 0
        if avisar and cambios:
            if "cancelada" in cambios:
                accion = "cancelada" if clase.cancelada else "reprogramada"
            else:
                accion = "cambio"
            if not (clase.cancelada and "cancelada" not in cambios):
                enviados = avisar_cambio_de_clase(clase, accion, antes)
    return clase, enviados


def mi_formacion(alumna, edicion_id, hoy=None):
    """Lo que ve una inscripta confirmada. Cualquier otra persona: 404 (ni se
    confirma que la cohorte exista)."""
    from cursos.models import Edicion

    if not inscripta_confirmada(alumna, edicion_id):
        raise ErrorDeNegocio("No encontramos esa formación.", code="no_encontrado", status_code=404)
    hoy = hoy or timezone.localdate()
    edicion = Edicion.objects.select_related("curso__escuela").get(pk=edicion_id)
    modulos = Modulo.objects.filter(edicion=edicion).prefetch_related("materiales__archivo")
    clases = Clase.objects.filter(edicion=edicion).select_related("modulo")
    return edicion, modulos, clases, hoy


def material_para_alumna(alumna, material_id, hoy=None):
    """Material subido a la plataforma, solo para una inscripta confirmada de su
    cohorte y con el módulo ya habilitado. Cualquier otro caso: 404."""
    no_encontrado = ErrorDeNegocio("No encontramos ese material.", code="no_encontrado", status_code=404)
    material = (
        Material.objects.select_related("modulo", "archivo").filter(pk=material_id, archivo__isnull=False).first()
    )
    if material is None or not inscripta_confirmada(alumna, material.modulo.edicion_id):
        raise no_encontrado
    hoy = hoy or timezone.localdate()
    if material.modulo.disponible_desde and material.modulo.disponible_desde > hoy:
        raise no_encontrado
    return material
