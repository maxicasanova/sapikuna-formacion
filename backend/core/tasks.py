from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMessage


@shared_task(autoretry_for=(Exception,), retry_backoff=60, retry_backoff_max=3600, max_retries=6)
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
