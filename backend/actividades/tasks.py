from celery import shared_task


@shared_task
def anunciar_actividades():
    from .services import anunciar_actividades as anunciar

    return anunciar()


@shared_task
def resumir_entregas():
    from .services import resumir_entregas as resumir

    return resumir()
