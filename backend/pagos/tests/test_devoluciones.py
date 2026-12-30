from decimal import Decimal
from unittest import mock

import pytest
from django.core import mail

from inscripciones.models import Inscripcion
from inscripciones.panel import resumen_edicion
from pagos import mercadopago_client
from pagos.models import Pago

from .test_mercadopago import _inscripcion_pendiente, _pago_mp, _webhook, plan  # noqa: F401


def _avisar(api_client, pago, capturar, data_id="123", **datos):
    escuela = pago.inscripcion.edicion.curso.escuela
    with mock.patch.object(mercadopago_client, "obtener_pago", return_value={**_pago_mp(pago), **datos}):
        with capturar(execute=True):
            respuesta = _webhook(api_client, escuela, data_id=data_id)
    assert respuesta.status_code == 200
    pago.refresh_from_db()
    return respuesta.json()["resultado"]


@pytest.fixture
def pagado(api_client, plan, django_capture_on_commit_callbacks):  # noqa: F811
    _, pago = _inscripcion_pendiente(plan)
    _avisar(api_client, pago, django_capture_on_commit_callbacks)
    mail.outbox.clear()
    return pago


@pytest.mark.django_db
def test_should_record_a_refund_once_and_warn_the_school_without_cancelling(
    api_client, pagado, django_capture_on_commit_callbacks
):
    datos = {"status": "refunded", "transaction_amount_refunded": 670000}
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, **datos)
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, **datos)

    assert pagado.monto_devuelto == Decimal("670000") and pagado.estado == Pago.Estado.APROBADO
    pagado.inscripcion.refresh_from_db()
    assert pagado.inscripcion.estado == Inscripcion.Estado.CONFIRMADA
    assert len(mail.outbox) == 1
    assert "devuelto" in mail.outbox[0].subject and "/panel" in mail.outbox[0].body
    assert resumen_edicion(pagado.inscripcion.edicion)["recaudado"][0]["total"] == "0.00"


@pytest.mark.django_db
def test_should_record_partial_refunds_and_warn_again_when_they_grow(
    api_client, pagado, django_capture_on_commit_callbacks
):
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, transaction_amount_refunded=100000)
    assert pagado.monto_devuelto == Decimal("100000")
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, transaction_amount_refunded=250000.5)
    assert pagado.monto_devuelto == Decimal("250000.50")
    assert len(mail.outbox) == 2


@pytest.mark.django_db
def test_should_record_a_chargeback_as_the_full_amount(api_client, pagado, django_capture_on_commit_callbacks):
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, status="charged_back")
    assert pagado.monto_devuelto == pagado.monto
    assert "Contracargo" in mail.outbox[0].subject


@pytest.mark.django_db
def test_should_ignore_the_refund_of_a_duplicate_charge(api_client, pagado, django_capture_on_commit_callbacks):
    resultado = _avisar(
        api_client, pagado, django_capture_on_commit_callbacks, data_id="999", status="refunded",
        transaction_amount_refunded=670000,
    )
    assert "ignorada" in resultado and pagado.monto_devuelto == 0


@pytest.mark.django_db
def test_should_ignore_a_refund_of_a_payment_that_never_counted(api_client, plan, django_capture_on_commit_callbacks):  # noqa: F811
    _, pago = _inscripcion_pendiente(plan)
    _avisar(api_client, pago, django_capture_on_commit_callbacks, status="refunded")
    assert pago.estado == Pago.Estado.PENDIENTE and pago.monto_devuelto == 0


@pytest.mark.django_db
def test_should_restore_the_amount_when_the_chargeback_is_won(api_client, pagado, django_capture_on_commit_callbacks):
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, status="charged_back", status_detail="in_process")
    assert pagado.monto_devuelto == pagado.monto
    assert "La disputa sigue abierta" in mail.outbox[0].body

    _avisar(api_client, pagado, django_capture_on_commit_callbacks, status="charged_back", status_detail="reimbursed")
    assert pagado.monto_devuelto == 0
    assert "recuperado" in mail.outbox[1].subject


@pytest.mark.django_db
def test_should_keep_the_amount_when_the_chargeback_is_lost(api_client, pagado, django_capture_on_commit_callbacks):
    for detalle in ("in_process", "settled"):
        _avisar(api_client, pagado, django_capture_on_commit_callbacks, status="charged_back", status_detail=detalle)
    assert pagado.monto_devuelto == pagado.monto
    assert len(mail.outbox) == 1


@pytest.mark.django_db
def test_should_restore_the_amount_when_the_payment_is_approved_again(
    api_client, pagado, django_capture_on_commit_callbacks
):
    _avisar(api_client, pagado, django_capture_on_commit_callbacks, status="charged_back")
    _avisar(api_client, pagado, django_capture_on_commit_callbacks)
    assert pagado.monto_devuelto == 0
