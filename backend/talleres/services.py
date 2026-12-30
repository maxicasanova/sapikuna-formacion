"""Talleres asincrónicos: pedidos desde la página, acceso a mano y lo que ve
la alumna. Spec: docs/specs/talleres-asincronicos.md."""
import csv
import io
import logging
import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Max
from django.template.loader import render_to_string
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email
from usuarios.contrasena import link_para_elegir_contrasena
from usuarios.email_confirmado import quitar_contrasena_sin_confirmar, tiene_acceso_al_panel
from usuarios.models import Usuario, UsuarioManager

from .models import Acceso, Leccion, MaterialTaller, Solicitud, Taller

logger = logging.getLogger(__name__)

ID_YOUTUBE = re.compile(r"^[A-Za-z0-9_-]{11}$")
HOSTS_YOUTUBE = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}
SOLICITUDES_POR_DIA = 200


def id_de_youtube(valor):
    """Id del video a partir de un link de YouTube (o del id solo). None si no es
    un link de YouTube válido: no se guarda ningún otro dominio."""
    valor = (valor or "").strip()
    if ID_YOUTUBE.match(valor):
        return valor
    try:
        url = urlparse(valor)
    except ValueError:
        return None
    if url.scheme not in ("http", "https"):
        return None
    host = (url.hostname or "").lower()
    candidato = None
    if host == "youtu.be":
        candidato = url.path.lstrip("/").split("/")[0]
    elif host in HOSTS_YOUTUBE:
        if url.path == "/watch":
            candidato = (parse_qs(url.query).get("v") or [""])[0]
        else:
            partes = url.path.strip("/").split("/")
            if len(partes) == 2 and partes[0] in ("embed", "shorts", "live", "v"):
                candidato = partes[1]
    return candidato if candidato and ID_YOUTUBE.match(candidato) else None


def _encolar(asunto, cuerpo, destinatarios, responder_a=None):
    def encolar():
        try:
            enviar_email.delay(asunto, cuerpo, destinatarios, responder_a)
        except Exception:
            logger.exception("No se pudo encolar el email %r", asunto)

    transaction.on_commit(encolar, robust=True)


# ── Pedidos desde la página ───────────────────────────────────────────────────


def crear_solicitud(escuela, datos, alumna=None, ahora=None):
    """Guarda el pedido y avisa a la escuela (con responder-a la persona, para
    pasarle el precio y la forma de pago) y a la persona (constancia).

    Tope global por día, como las interesadas: más pedidos que los que la
    escuela recibe en meses suenan a abuso; se dejan de guardar y se registra."""
    ahora = ahora or timezone.now()
    desde = ahora - timedelta(days=1)
    if Solicitud.objects.filter(escuela=escuela, created_at__gte=desde).count() >= SOLICITUDES_POR_DIA:
        logger.warning("Tope diario de solicitudes de talleres alcanzado; no se guarda el pedido.")
        return None
    with transaction.atomic():
        solicitud = Solicitud.objects.create(
            escuela=escuela, alumna=alumna if alumna and alumna.is_authenticated else None, **datos
        )
        contexto = {
            "solicitud": solicitud,
            "escuela": escuela,
            "url_panel": f"{settings.FRONTEND_URL}/panel/talleres/solicitudes",
        }
        _encolar(
            f"[{escuela.nombre}] Pedido de taller: {solicitud.que_pidio}",
            render_to_string("emails/solicitud_escuela.txt", contexto),
            [escuela.email_contacto],
            responder_a=solicitud.email,
        )
        _encolar(
            f"{escuela.nombre}: recibimos tu pedido",
            render_to_string("emails/solicitud_constancia.txt", contexto),
            [solicitud.email],
            responder_a=escuela.email_contacto,
        )
    return solicitud


def atender_solicitud(solicitud, usuario, ahora=None):
    if solicitud.atendida_en is None:
        solicitud.atendida_en = ahora or timezone.now()
        solicitud.atendida_por = usuario
        solicitud.save(update_fields=["atendida_en", "atendida_por"])
    return solicitud


# ── Orden de las clases ───────────────────────────────────────────────────────


def siguiente_orden(taller):
    ultimo = taller.lecciones.aggregate(m=Max("orden"))["m"]
    return 0 if ultimo is None else ultimo + 1


def reordenar_lecciones(taller, ids):
    """Deja las clases del taller en el orden de `ids` (0, 1, 2…), en una sola
    transacción. `ids` tiene que ser exactamente el conjunto de clases del taller."""
    with transaction.atomic():
        lecciones = {l.pk: l for l in Leccion.objects.select_for_update().filter(taller=taller)}
        if len(ids) != len(set(ids)) or set(ids) != set(lecciones):
            raise ErrorDeNegocio(
                "La lista no coincide con las clases del taller. Recargá la página.", code="orden_desactualizado"
            )
        for posicion, pk in enumerate(ids):
            lecciones[pk].orden = posicion
        Leccion.objects.bulk_update(lecciones.values(), ["orden"])


# ── Acceso a mano ─────────────────────────────────────────────────────────────


def dar_acceso(*, email, talleres, otorgado_por, nombre="", apellido="", nota="", solicitud=None, ahora=None):
    """Da acceso a uno o más talleres a un email (lo hace la escuela desde el
    panel: alumnas que pagaron por fuera, del exterior o excepciones).

    - Sin cuenta con ese email: se crea sin contraseña y el email trae el link
      para elegirla. Si ya tenía cuenta sin contraseña (el link anterior venció),
      se le manda uno nuevo.
    - Un taller al que ya tiene acceso vigente no se duplica.
    Devuelve (usuario, accesos_nuevos, cuenta_nueva)."""
    ahora = ahora or timezone.now()
    email = UsuarioManager.normalizar_email(email)
    talleres = list({t.pk: t for t in talleres}.values())
    if not talleres:
        raise ErrorDeNegocio("Elegí al menos un taller.", code="sin_talleres", status_code=400)
    with transaction.atomic():
        usuario = Usuario.objects.select_for_update().filter(email=email).first()
        cuenta_nueva = usuario is None
        if cuenta_nueva:
            try:
                with transaction.atomic():
                    usuario = Usuario.objects.create_user(email=email, first_name=nombre, last_name=apellido)
                    usuario.set_unusable_password()
                    usuario.save(update_fields=["password"])
            except IntegrityError:  # se creó la misma cuenta a la vez (registro u otro panel)
                usuario = Usuario.objects.select_for_update().get(email=email)
                cuenta_nueva = False
        if not usuario.is_active:
            raise ErrorDeNegocio("Esa cuenta está desactivada.", code="cuenta_inactiva")

        ya_tiene = set(
            Acceso.objects.filter(alumna=usuario, taller__in=talleres, revocado_en__isnull=True).values_list(
                "taller_id", flat=True
            )
        )
        nuevos = []
        for t in talleres:
            if t.pk in ya_tiene:
                continue
            try:
                with transaction.atomic():
                    nuevos.append(
                        Acceso.objects.create(
                            alumna=usuario, taller=t, origen=Acceso.Origen.MANUAL, otorgado_por=otorgado_por,
                            otorgado_en=ahora, nota=nota,
                        )
                    )
            except IntegrityError:  # otro proceso le dio el mismo acceso a la vez: ya lo tiene
                pass
        if solicitud is not None:
            atender_solicitud(solicitud, otorgado_por, ahora)

        # Si nadie confirmó ese email, la contraseña pudo ponerla otra persona: no
        # puede heredar los talleres. El email trae el link para elegir una nueva.
        # Con las cuentas del panel no: las crea la escuela y quedarían afuera.
        contrasena_quitada = bool(nuevos) and not tiene_acceso_al_panel(usuario) and quitar_contrasena_sin_confirmar(usuario)
        sin_contrasena = not usuario.has_usable_password()
        if nuevos or sin_contrasena:
            _avisar_acceso(usuario, [a.taller for a in nuevos] or talleres, sin_contrasena, contrasena_quitada)
    return usuario, nuevos, cuenta_nueva


def _avisar_acceso(usuario, talleres, sin_contrasena, contrasena_quitada):
    escuela = talleres[0].escuela
    contexto = {
        "nombre": usuario.first_name or usuario.email,
        "talleres": talleres,
        "escuela": escuela,
        "url_mis_talleres": f"{settings.FRONTEND_URL}/mis-talleres",
        "link_contrasena": link_para_elegir_contrasena(usuario) if sin_contrasena else "",
        "contrasena_quitada": contrasena_quitada,
        "horas": settings.PASSWORD_RESET_TIMEOUT // 3600,
    }
    asunto = "ya tenés acceso a tu taller" if len(talleres) == 1 else "ya tenés acceso a tus talleres"
    _encolar(
        f"{escuela.nombre}: {asunto}",
        render_to_string("emails/acceso_taller.txt", contexto),
        [usuario.email],
        responder_a=escuela.email_contacto,
    )


def quitar_acceso(acceso, usuario, ahora=None):
    """Corta el acceso (no borra el registro: queda quién y cuándo). Los pagos,
    si los hubo, se resuelven por fuera."""
    with transaction.atomic():
        acceso = Acceso.objects.select_for_update().get(pk=acceso.pk)
        if acceso.revocado_en is not None:
            raise ErrorDeNegocio("Ese acceso ya estaba quitado.", code="ya_revocado")
        acceso.revocado_en = ahora or timezone.now()
        acceso.revocado_por = usuario
        acceso.save(update_fields=["revocado_en", "revocado_por"])
    return acceso


def exportar_accesos_csv(queryset):
    """CSV para Excel en español: UTF-8 con BOM y separador ";"."""
    from inscripciones.panel import _celda_segura

    salida = io.StringIO()
    salida.write("﻿")
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(["Taller", "Nombre", "Apellido", "Email", "Origen", "Desde", "Quitado"])
    for a in queryset:
        escritor.writerow(
            [
                _celda_segura(a.taller.nombre),
                _celda_segura(a.alumna.first_name),
                _celda_segura(a.alumna.last_name),
                _celda_segura(a.alumna.email),
                a.get_origen_display(),
                timezone.localtime(a.otorgado_en).strftime("%d/%m/%Y %H:%M"),
                timezone.localtime(a.revocado_en).strftime("%d/%m/%Y %H:%M") if a.revocado_en else "",
            ]
        )
    return salida.getvalue()


# ── Lo que ve la alumna ───────────────────────────────────────────────────────


def _no_encontrado(que="ese taller"):
    return ErrorDeNegocio(f"No encontramos {que}.", code="no_encontrado", status_code=404)


def tiene_acceso(alumna, taller_id):
    return Acceso.objects.filter(alumna=alumna, taller_id=taller_id, revocado_en__isnull=True).exists()


def mis_talleres(alumna):
    return (
        Taller.objects.filter(accesos__alumna=alumna, accesos__revocado_en__isnull=True)
        .distinct()
        .prefetch_related("lecciones")
    )


def taller_para_alumna(alumna, slug):
    """Con acceso vigente: el taller con sus clases y material. Cualquier otro
    caso (no existe, sin acceso, acceso quitado): 404, sin decir cuál."""
    # TODO multi-escuela: el slug es único por escuela; acá hay que filtrar por la escuela del sitio.
    taller = Taller.objects.select_related("escuela").filter(slug=slug, escuela__activa=True).first()
    if taller is None or not tiene_acceso(alumna, taller.pk):
        raise _no_encontrado()
    return taller


def material_para_alumna(alumna, material_id):
    material = (
        MaterialTaller.objects.select_related("archivo").filter(pk=material_id, archivo__isnull=False).first()
    )
    if material is None or not tiene_acceso(alumna, material.taller_id):
        raise _no_encontrado("ese material")
    return material
