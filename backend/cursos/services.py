from django.utils import timezone

from .models import PlanPago


def monto_primer_pago(plan):
    """(concepto, numero_cuota, monto) del pago que confirma la inscripción.

    El monto sale siempre del plan guardado, nunca de lo que mande el frontend.
    """
    if plan.tipo == PlanPago.Tipo.UNICO:
        return "pago_unico", None, plan.monto_cuota
    if plan.tipo == PlanPago.Tipo.MATRICULA_CUOTAS:
        return "matricula", None, plan.monto_matricula
    return "cuota", 1, plan.monto_cuota


def lugares_ocupados(edicion, ahora=None):
    """Inscripciones confirmadas + pendientes de pago con la reserva vigente."""
    from inscripciones.models import Inscripcion

    ahora = ahora or timezone.now()
    confirmadas = edicion.inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count()
    reservas_vigentes = edicion.inscripciones.filter(
        estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en__gt=ahora
    ).count()
    return confirmadas + reservas_vigentes


def hay_lugar(edicion, ahora=None):
    if edicion.cupo is None:
        return True
    return lugares_ocupados(edicion, ahora) < edicion.cupo
