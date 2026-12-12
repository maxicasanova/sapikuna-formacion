import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.utils import timezone

from escuelas.tests.factories import InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from inscripciones.services import vencer_reservas
from pagos.models import Pago
from pagos.services import aprobar_pago, crear_pago_inicial


def _en_paralelo(*funciones):
    barrera = threading.Barrier(len(funciones))
    errores = []

    def correr(funcion):
        try:
            barrera.wait()
            funcion()
        except Exception as error:  # pragma: no cover - se reporta abajo
            errores.append(error)
        finally:
            connection.close()

    hilos = [threading.Thread(target=correr, args=(f,)) for f in funciones]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    assert errores == []


@pytest.mark.django_db(transaction=True)
def test_should_never_expire_an_enrollment_that_a_webhook_is_confirming_at_the_same_time():
    # La reserva ya venció y llegan a la vez el pago y la tarea de vencimiento:
    # la inscripción tiene que quedar confirmada (la plata entró), nunca vencida.
    for _ in range(5):
        plan = PlanPagoFactory(monto_cuota=Decimal("1000"))
        inscripcion = InscripcionFactory(
            plan=plan,
            estado=Inscripcion.Estado.PENDIENTE_PAGO,
            reserva_vence_en=timezone.now() - timedelta(minutes=1),
        )
        pago = crear_pago_inicial(inscripcion)
        pago_mp = {"status": "approved", "transaction_amount": 1000.0, "currency_id": pago.moneda}

        _en_paralelo(
            lambda: aprobar_pago(pago, pago_mp, mp_payment_id="1"),
            lambda: vencer_reservas(Inscripcion.objects.filter(pk=inscripcion.pk)),
        )

        inscripcion.refresh_from_db()
        pago.refresh_from_db()
        assert pago.estado == Pago.Estado.APROBADO
        assert inscripcion.estado == Inscripcion.Estado.CONFIRMADA


@pytest.mark.django_db(transaction=True)
def test_should_approve_only_once_when_the_same_webhook_arrives_twice_at_the_same_time():
    plan = PlanPagoFactory(monto_cuota=Decimal("1000"))
    inscripcion = InscripcionFactory(
        plan=plan,
        estado=Inscripcion.Estado.PENDIENTE_PAGO,
        reserva_vence_en=timezone.now() + timedelta(minutes=30),
    )
    pago = crear_pago_inicial(inscripcion)
    pago_mp = {"status": "approved", "transaction_amount": 1000.0, "currency_id": pago.moneda}
    resultados = []

    _en_paralelo(
        lambda: resultados.append(aprobar_pago(pago, pago_mp, mp_payment_id="1")),
        lambda: resultados.append(aprobar_pago(pago, pago_mp, mp_payment_id="1")),
    )

    assert sorted(resultados) == ["confirmada", "idempotente: ya estaba aprobado"]
    inscripcion.refresh_from_db()
    assert inscripcion.estado == Inscripcion.Estado.CONFIRMADA
