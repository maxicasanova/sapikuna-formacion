from celery import shared_task


@shared_task
def enviar_avisos_apertura(ids, edicion_id):
    from .services import enviar_avisos

    enviar_avisos(ids, edicion_id)


@shared_task
def enviar_avisos_residencia(ids, residencia_id):
    from .residencias import enviar_avisos

    enviar_avisos(ids, residencia_id)
