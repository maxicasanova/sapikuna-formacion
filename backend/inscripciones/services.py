from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from cursos.models import Edicion, PlanPago
from cursos.serializers import inscripcion_abierta_ahora
from cursos.services import hay_lugar
from pagos.services import crear_pago_inicial, preparar_checkout, preparar_reintento

from .models import ESTADOS_ACTIVOS, Inscripcion


def vencer_reservas(queryset, ahora=None):
    """Pasa a `vencida` las inscripciones pendientes de pago cuya reserva ya
    venció (liberando el lugar) y sus pagos pendientes a `vencido`.

    La usa crear_inscripcion para que una reserva vencida no bloquee volver a
    inscribirse, y la va a usar la tarea periódica de expiración (bloque 4).
    Devuelve la cantidad de inscripciones vencidas.
    """
    from pagos.models import Pago

    ahora = ahora or timezone.now()
    vencidas = list(
        queryset.filter(estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en__lte=ahora).values_list(
            "pk", flat=True
        )
    )
    if not vencidas:
        return 0
    Inscripcion.objects.filter(pk__in=vencidas).update(estado=Inscripcion.Estado.VENCIDA, updated_at=ahora)
    Pago.objects.filter(inscripcion_id__in=vencidas, estado=Pago.Estado.PENDIENTE).update(
        estado=Pago.Estado.VENCIDO, updated_at=ahora
    )
    return len(vencidas)


def crear_inscripcion(*, alumna, edicion_id, plan_id, datos, ahora=None):
    """Crea una inscripción ocupando un lugar si hay, o en lista de espera si no.

    Todo dentro de una transacción con select_for_update sobre la edición: dos
    personas que se inscriben a la vez por el último lugar quedan serializadas
    y nunca se vende el mismo lugar dos veces.

    Devuelve (inscripcion, pago_inicial_o_None).
    """
    ahora = ahora or timezone.now()
    with transaction.atomic():
        try:
            edicion = Edicion.objects.select_for_update(of=("self",)).get(
                pk=edicion_id, curso__publicado=True, curso__escuela__activa=True
            )
        except Edicion.DoesNotExist:
            raise ErrorDeNegocio("La formación no existe.", code="edicion_inexistente", status_code=404)

        if not inscripcion_abierta_ahora(edicion, ahora):
            raise ErrorDeNegocio("La inscripción está cerrada.", code="inscripcion_cerrada", status_code=400)

        plan = PlanPago.objects.filter(pk=plan_id, edicion=edicion, activo=True).first()
        if plan is None:
            raise ErrorDeNegocio("El plan de pago no es válido para esta formación.", code="plan_invalido", status_code=400)

        # Una reserva propia ya vencida no cuenta como inscripción activa.
        vencer_reservas(Inscripcion.objects.filter(alumna=alumna, edicion=edicion), ahora)

        if Inscripcion.objects.filter(alumna=alumna, edicion=edicion, estado__in=ESTADOS_ACTIVOS).exists():
            raise ErrorDeNegocio("Ya tenés una inscripción activa en esta formación.", code="inscripcion_existente")

        con_lugar = hay_lugar(edicion, ahora)
        try:
            inscripcion = Inscripcion.objects.create(
                alumna=alumna,
                edicion=edicion,
                plan=plan,
                estado=Inscripcion.Estado.PENDIENTE_PAGO if con_lugar else Inscripcion.Estado.LISTA_ESPERA,
                reserva_vence_en=ahora + timedelta(minutes=edicion.minutos_reserva_pago) if con_lugar else None,
                acepto_terminos_en=ahora,
                **datos,
            )
        except IntegrityError:
            # Red de seguridad del constraint una_inscripcion_activa_por_edicion.
            raise ErrorDeNegocio("Ya tenés una inscripción activa en esta formación.", code="inscripcion_existente")

        pago = crear_pago_inicial(inscripcion) if con_lugar else None
    return inscripcion, pago


def reintentar_pago(inscripcion, ahora=None):
    """Genera un link de pago nuevo para el pago inicial de una inscripción con
    la reserva todavía vigente (por ejemplo, después de un pago rechazado)."""
    from pagos.models import Pago

    ahora = ahora or timezone.now()
    with transaction.atomic():
        inscripcion = Inscripcion.objects.select_for_update().get(pk=inscripcion.pk)
        if inscripcion.estado != Inscripcion.Estado.PENDIENTE_PAGO:
            raise ErrorDeNegocio("Esta inscripción no tiene un pago pendiente.", code="sin_pago_pendiente")
        if inscripcion.reserva_vence_en is None or inscripcion.reserva_vence_en <= ahora:
            raise ErrorDeNegocio(
                "Tu reserva venció. Volvé a inscribirte para tomar un lugar.", code="reserva_vencida"
            )
        pago = (
            inscripcion.pagos.filter(estado__in=[Pago.Estado.PENDIENTE, Pago.Estado.RECHAZADO])
            .order_by("id")
            .first()
        )
        if pago is None:
            raise ErrorDeNegocio("Esta inscripción no tiene un pago pendiente.", code="sin_pago_pendiente")
        preparar_reintento(pago)
    return preparar_checkout(pago)
