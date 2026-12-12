from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from escuelas.tests.factories import InscripcionFactory
from pagos.models import Pago


def _pago(inscripcion, **kwargs):
    datos = {"concepto": Pago.Concepto.CUOTA, "numero_cuota": 1, "monto": Decimal("90000"), "moneda": "ARS"}
    datos.update(kwargs)
    return Pago.objects.create(inscripcion=inscripcion, **datos)


@pytest.mark.django_db
def test_should_set_external_reference_with_enrollment_and_payment_ids_when_saving():
    inscripcion = InscripcionFactory()
    pago = _pago(inscripcion)
    pago.refresh_from_db()
    assert pago.external_reference == f"insc-{inscripcion.pk}-pago-{pago.pk}"


@pytest.mark.django_db
def test_should_block_duplicated_installment_number_when_same_enrollment():
    inscripcion = InscripcionFactory()
    _pago(inscripcion, numero_cuota=2)
    with pytest.raises(IntegrityError), transaction.atomic():
        _pago(inscripcion, numero_cuota=2)


@pytest.mark.django_db
def test_should_allow_enrollment_fee_and_first_installment_together():
    inscripcion = InscripcionFactory()
    _pago(inscripcion, concepto=Pago.Concepto.MATRICULA, numero_cuota=None)
    _pago(inscripcion, numero_cuota=1)
    assert inscripcion.pagos.count() == 2
