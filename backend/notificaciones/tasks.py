from celery import shared_task


@shared_task
def borrar_notificaciones_viejas():
    from .services import borrar_viejas

    return borrar_viejas()
