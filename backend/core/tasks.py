import smtplib

from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMessage


# Solo se reintentan fallas transitorias de conexión; un destinatario rechazado
# o un header inválido no se arreglan reintentando.
ERRORES_TRANSITORIOS = (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, OSError)


@shared_task(autoretry_for=ERRORES_TRANSITORIOS, retry_backoff=60, retry_backoff_max=3600, max_retries=6)
def enviar_email(asunto, cuerpo, destinatarios, responder_a=None):
    """Envía un email de texto. Corre en el worker (nunca en el request) y
    reintenta con backoff si el SMTP falla."""
    EmailMessage(
        subject=asunto,
        body=cuerpo,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=destinatarios,
        reply_to=[responder_a] if responder_a else None,
    ).send()


@shared_task
def revisar_backups():
    """Una vez por día (CELERY_BEAT_SCHEDULE): avisa por email si el último
    backup es viejo o si la copia a Drive falló o no está configurada."""
    from .alertas import avisar_problemas_de_backups

    return avisar_problemas_de_backups()
