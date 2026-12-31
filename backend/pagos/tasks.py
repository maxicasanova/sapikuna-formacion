from celery import shared_task

from inscripciones.models import Inscripcion
from inscripciones.services import vencer_reservas


@shared_task
def expirar_reservas_vencidas():
    """Cada 5 minutos (CELERY_BEAT_SCHEDULE): libera los lugares de las
    inscripciones con el pago pendiente y la reserva vencida."""
    return vencer_reservas(Inscripcion.objects.all())


@shared_task
def recordar_vencimientos_de_cuotas():
    """Una vez por día (CELERY_BEAT_SCHEDULE)."""
    from .services import recordar_vencimientos

    return recordar_vencimientos()
