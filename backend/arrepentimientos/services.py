from datetime import timedelta

from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email
from escuelas.models import Escuela

from .models import SolicitudArrepentimiento


# Topes de la constancia por email (el formulario es público y no exige
# cuenta: sin topes se podría usar para mandar emails a terceros). La
# solicitud se registra y el código se muestra en pantalla igual.
CONSTANCIAS_POR_EMAIL_POR_DIA = 3
CONSTANCIAS_POR_DIA = 100


def _puede_mandar_constancia(email, ahora):
    desde = ahora - timedelta(days=1)
    recientes = SolicitudArrepentimiento.objects.filter(created_at__gte=desde)
    return (
        recientes.filter(email__iexact=email).count() <= CONSTANCIAS_POR_EMAIL_POR_DIA
        and recientes.count() <= CONSTANCIAS_POR_DIA
    )


def registrar_arrepentimiento(*, escuela_slug, datos, usuario=None):
    """Registra la solicitud, devuelve su código y avisa por email a la
    persona (constancia con el código, sin texto libre de quien la envió) y a
    la escuela (siempre)."""
    escuela = Escuela.objects.filter(slug=escuela_slug, activa=True).first()
    if escuela is None:
        raise ErrorDeNegocio("No encontramos la escuela.", code="escuela_inexistente", status_code=404)

    with transaction.atomic():
        solicitud = SolicitudArrepentimiento.objects.create(
            escuela=escuela, usuario=usuario if usuario and usuario.is_authenticated else None, **datos
        )
        contexto = {
            "solicitud": solicitud,
            "escuela": escuela,
            "fecha": timezone.localtime(solicitud.created_at).strftime("%d/%m/%Y %H:%M"),
        }
        constancia = render_to_string("emails/arrepentimiento_constancia.txt", contexto)
        aviso = render_to_string("emails/arrepentimiento_escuela.txt", contexto)
        if _puede_mandar_constancia(solicitud.email, solicitud.created_at):
            transaction.on_commit(
                lambda: _encolar(
                    f"{escuela.nombre}: recibimos tu pedido de arrepentimiento ({solicitud.codigo})",
                    constancia,
                    [solicitud.email],
                    escuela.email_contacto,
                ),
                robust=True,
            )
        transaction.on_commit(
            lambda: _encolar(
                f"[{escuela.nombre}] Botón de arrepentimiento: {solicitud.codigo}",
                aviso,
                [escuela.email_contacto],
                solicitud.email,
            ),
            robust=True,
        )
    return solicitud


def _encolar(asunto, cuerpo, destinatarios, responder_a):
    import logging

    try:
        enviar_email.delay(asunto, cuerpo, destinatarios, responder_a)
    except Exception:
        # La solicitud ya quedó registrada (y el código se mostró en pantalla).
        logging.getLogger(__name__).exception("No se pudo encolar el email de arrepentimiento %r", asunto)
