from celery import shared_task


@shared_task
def enviar_avisos_apertura(ids, edicion_id):
    from .services import enviar_avisos

    enviar_avisos(ids, edicion_id)
