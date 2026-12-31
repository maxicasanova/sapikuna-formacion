from celery import shared_task


@shared_task
def limpiar_archivos_huerfanos():
    from .services import limpiar_huerfanos

    return limpiar_huerfanos()
