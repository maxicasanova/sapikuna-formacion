"""Emails de la inscripción (spec, sección 5). Texto plano, en castellano
rioplatense, con el nombre y el contacto de la escuela.

Cada función arma el mensaje y lo encola en Celery recién cuando la transacción
confirma (on_commit): un email nunca sale por algo que después se revierte.
"""
from django.conf import settings
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.formats import number_format

from core.tasks import enviar_email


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
    transaction.on_commit(
        lambda: enviar_email.delay(asunto, cuerpo, destinatarios, responder_a)
    )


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
    return timezone.localtime(momento).strftime("%d/%m/%Y a las %H:%M") if momento else ""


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
