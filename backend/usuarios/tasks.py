from celery import shared_task

from . import contrasena


@shared_task
def mandar_link_restablecimiento(email):
    return contrasena.mandar_link(email)
