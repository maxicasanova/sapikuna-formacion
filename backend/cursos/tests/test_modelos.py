from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from cursos.models import PlanPago
from cursos.services import hay_lugar, lugares_ocupados, monto_primer_pago
from escuelas.tests.factories import EdicionFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion


def _plan(**kwargs):
    base = {"nombre": "Plan", "monto_cuota": Decimal("1000"), "cantidad_cuotas": 1, "tipo": PlanPago.Tipo.UNICO}
    base.update(kwargs)
    return PlanPago(edicion_id=1, **base)


def test_should_accept_single_payment_plan_when_it_has_one_installment():
    _plan().clean()


def test_should_reject_single_payment_plan_when_it_has_enrollment_fee():
    with pytest.raises(ValidationError) as error:
        _plan(monto_matricula=Decimal("10")).clean()
    assert "monto_matricula" in error.value.message_dict


def test_should_require_fee_and_first_due_date_when_plan_is_fee_plus_installments():
    with pytest.raises(ValidationError) as error:
        _plan(tipo=PlanPago.Tipo.MATRICULA_CUOTAS, cantidad_cuotas=6).clean()
    assert {"monto_matricula", "fecha_primera_cuota"} <= set(error.value.message_dict)


def test_should_require_at_least_two_installments_when_plan_is_installments_only():
    with pytest.raises(ValidationError) as error:
        _plan(tipo=PlanPago.Tipo.CUOTAS, cantidad_cuotas=1, fecha_primera_cuota=date(2027, 4, 10)).clean()
    assert "cantidad_cuotas" in error.value.message_dict


def test_should_reject_plan_when_amount_is_not_positive():
    with pytest.raises(ValidationError) as error:
        _plan(monto_cuota=Decimal("0")).clean()
    assert "monto_cuota" in error.value.message_dict


def test_should_add_fee_and_installments_when_computing_total():
    plan = _plan(
        tipo=PlanPago.Tipo.MATRICULA_CUOTAS,
        monto_matricula=Decimal("50000"),
        monto_cuota=Decimal("90000"),
        cantidad_cuotas=6,
    )
    assert plan.total == Decimal("590000")


def test_should_charge_enrollment_fee_first_when_plan_is_fee_plus_installments():
    plan = _plan(tipo=PlanPago.Tipo.MATRICULA_CUOTAS, monto_matricula=Decimal("45000"), cantidad_cuotas=6)
    assert monto_primer_pago(plan) == ("matricula", None, Decimal("45000"))


def test_should_charge_first_installment_first_when_plan_is_installments_only():
    plan = _plan(tipo=PlanPago.Tipo.CUOTAS, monto_cuota=Decimal("230000"), cantidad_cuotas=3)
    assert monto_primer_pago(plan) == ("cuota", 1, Decimal("230000"))


def test_should_charge_full_amount_first_when_plan_is_single_payment():
    assert monto_primer_pago(_plan(monto_cuota=Decimal("670000"))) == ("pago_unico", None, Decimal("670000"))


def test_should_reject_edition_when_end_date_is_before_start_date():
    edicion = EdicionFactory.build(fecha_inicio=date(2027, 4, 1), fecha_fin=date(2027, 3, 1))
    with pytest.raises(ValidationError):
        edicion.clean()


@pytest.mark.django_db
def test_should_count_confirmed_and_current_reservations_when_computing_occupied_places():
    plan = PlanPagoFactory(edicion__cupo=3)
    edicion = plan.edicion
    ahora = timezone.now()
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    InscripcionFactory(
        plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=ahora + timedelta(minutes=30)
    )
    # No ocupan lugar: reserva vencida, lista de espera, cancelada, vencida.
    InscripcionFactory(
        plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=ahora - timedelta(minutes=1)
    )
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CANCELADA)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.VENCIDA)

    assert lugares_ocupados(edicion, ahora) == 2
    assert hay_lugar(edicion, ahora) is True


@pytest.mark.django_db
def test_should_report_no_place_when_occupied_reaches_quota():
    plan = PlanPagoFactory(edicion__cupo=1)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    assert hay_lugar(plan.edicion) is False


@pytest.mark.django_db
def test_should_always_have_place_when_edition_has_no_quota():
    plan = PlanPagoFactory(edicion__cupo=None)
    InscripcionFactory.create_batch(5, plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    assert hay_lugar(plan.edicion) is True
