"""Emails de la inscripción (spec, sección 5). Texto plano, en castellano
rioplatense, con el nombre y el contacto de la escuela.

Cada función arma el mensaje y lo encola en Celery recién cuando la transacción
confirma (on_commit): un email nunca sale por algo que después se revierte.
"""
import logging

from django.conf import settings
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.formats import number_format

from core.tasks import enviar_email

logger = logging.getLogger(__name__)


def _contexto(inscripcion, **extra):
    escuela = inscripcion.edicion.curso.escuela
    contexto = {
        "inscripcion": inscripcion,
        "alumna": inscripcion.alumna,
        "nombre": inscripcion.alumna.first_name or inscripcion.alumna.email,
        "edicion": inscripcion.edicion,
        "curso": inscripcion.edicion.curso,
        "plan": inscripcion.plan,
        "escuela": escuela,
        "url_inscripcion": f"{settings.FRONTEND_URL}/inscripciones/{inscripcion.pk}/resultado",
    }
    contexto.update(extra)
    return contexto


def _encolar(asunto, plantilla, contexto, destinatarios, responder_a=None):
    cuerpo = render_to_string(f"emails/{plantilla}.txt", contexto)

    def encolar():
        try:
            enviar_email.delay(asunto, cuerpo, destinatarios, responder_a)
        except Exception:
            # Redis caído: el email se pierde, pero nunca una inscripción o un
            # webhook de pago (que respondería 500 y no volvería a avisar).
            logger.exception("No se pudo encolar el email %r para %s", asunto, destinatarios)

    transaction.on_commit(encolar, robust=True)


def _a_la_alumna(inscripcion, asunto, plantilla, **extra):
    escuela = inscripcion.edicion.curso.escuela
    _encolar(
        f"{escuela.nombre}: {asunto}",
        plantilla,
        _contexto(inscripcion, **extra),
        [inscripcion.alumna.email],
        responder_a=escuela.email_contacto,
    )


def formato_monto(monto):
    """90000 → "90.000,00" (formato argentino)."""
    return number_format(monto, decimal_pos=2, use_l10n=True, force_grouping=True)


def _hora_local(momento):
    # La escuela también inscribe desde el exterior: aclarar la zona horaria.
    return timezone.localtime(momento).strftime("%d/%m/%Y a las %H:%M (hora de Argentina)") if momento else ""


def inscripcion_pendiente_de_pago(inscripcion, url_pago):
    """1. Inscripción recibida, pago pendiente (link y vencimiento de la reserva)."""
    _a_la_alumna(
        inscripcion,
        "tu lugar está reservado",
        "pendiente_pago",
        url_pago=url_pago or _contexto(inscripcion)["url_inscripcion"],
        vence=_hora_local(inscripcion.reserva_vence_en),
    )


def inscripcion_confirmada(inscripcion, pago):
    """2. Inscripción confirmada (plan, monto pagado, próximas cuotas)."""
    from pagos.models import Pago

    cuotas = list(
        inscripcion.pagos.filter(estado=Pago.Estado.PENDIENTE, concepto=Pago.Concepto.CUOTA).order_by(
            "numero_cuota"
        )
    )
    _a_la_alumna(inscripcion, "¡tu inscripción está confirmada!", "confirmada", pago=pago, cuotas=cuotas)


def lista_de_espera(inscripcion):
    """3. Quedaste en lista de espera."""
    _a_la_alumna(inscripcion, "quedaste en lista de espera", "lista_espera")


def lugar_liberado(inscripcion, url_pago):
    """4. Se liberó un lugar (con link para pagar). Lo usa "ofrecer lugar" del panel."""
    _a_la_alumna(
        inscripcion,
        "se liberó un lugar para vos",
        "lugar_liberado",
        url_pago=url_pago or _contexto(inscripcion)["url_inscripcion"],
        vence=_hora_local(inscripcion.reserva_vence_en),
    )


def inscripcion_cancelada(inscripcion, estado_anterior):
    """La escuela canceló la inscripción desde el panel. El texto cambia según
    lo que tenía: un link de pago que ya no sirve, un lugar en la lista de
    espera o pagos hechos (la devolución se coordina por fuera, spec)."""
    from .models import Inscripcion

    _a_la_alumna(
        inscripcion,
        "tu inscripción fue dada de baja",
        "cancelada",
        tenia_link_de_pago=estado_anterior == Inscripcion.Estado.PENDIENTE_PAGO,
        estaba_en_espera=estado_anterior == Inscripcion.Estado.LISTA_ESPERA,
        estaba_confirmada=estado_anterior == Inscripcion.Estado.CONFIRMADA,
    )


def a_la_escuela(inscripcion, asunto, mensaje):
    """5. Avisos a la escuela (nueva confirmada, monto distinto, sin lugar, etc.)."""
    escuela = inscripcion.edicion.curso.escuela
    _encolar(
        f"[{escuela.nombre}] {asunto}",
        "aviso_escuela",
        _contexto(inscripcion, mensaje=mensaje, url_admin=f"{settings.FRONTEND_URL}/admin/"),
        [escuela.email_contacto],
    )


def nueva_inscripcion_confirmada(inscripcion, pago):
    a_la_escuela(
        inscripcion,
        "Nueva inscripción confirmada",
        f"{inscripcion.alumna.get_full_name() or inscripcion.alumna.email} ({inscripcion.alumna.email}) "
        f"confirmó su inscripción a {inscripcion.edicion.curso.nombre} · {inscripcion.edicion.nombre} "
        f"con el plan «{inscripcion.plan.nombre}». Pagó {pago.moneda} {formato_monto(pago.monto)}.",
    )


def _contexto_cuota(inscripcion, pago):
    return {
        "pago": pago,
        "monto": f"{pago.moneda} {formato_monto(pago.monto)}",
        "vence": pago.vencimiento.strftime("%d/%m/%Y") if pago.vencimiento else "",
        "url_pagar": f"{settings.FRONTEND_URL}/mis-inscripciones",
    }


def recordatorio_cuota(inscripcion, pago):
    """Aviso unos días antes del vencimiento de una cuota."""
    _a_la_alumna(
        inscripcion,
        f"tu cuota {pago.numero_cuota} vence el {pago.vencimiento:%d/%m}",
        "recordatorio_cuota",
        **_contexto_cuota(inscripcion, pago),
    )


def cuota_vencida(inscripcion, pago):
    """Aviso al día siguiente del vencimiento si la cuota sigue impaga."""
    _a_la_alumna(
        inscripcion,
        f"tu cuota {pago.numero_cuota} está vencida",
        "cuota_vencida",
        **_contexto_cuota(inscripcion, pago),
    )


def cuota_acreditada(inscripcion, pago):
    """Constancia cuando Mercado Pago acredita una cuota."""
    _a_la_alumna(
        inscripcion,
        f"recibimos el pago de tu cuota {pago.numero_cuota}",
        "cuota_acreditada",
        **_contexto_cuota(inscripcion, pago),
    )
