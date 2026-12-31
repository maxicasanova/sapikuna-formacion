import hashlib
import hmac
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from cursos.models import PlanPago
from escuelas.tests.factories import EdicionFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from pagos import mercadopago_client
from pagos.models import ConfiguracionMercadoPago, Pago
from pagos.services import crear_pago_inicial, generar_cuotas
from pagos.tasks import expirar_reservas_vencidas

SECRETO = "secreto-de-prueba"


def _configurar(escuela):
    return ConfiguracionMercadoPago.objects.create(
        escuela=escuela, public_key="pk", access_token="tok", webhook_secret=SECRETO
    )


def _inscripcion_pendiente(plan, **extra):
    inscripcion = InscripcionFactory(
        plan=plan,
        estado=Inscripcion.Estado.PENDIENTE_PAGO,
        reserva_vence_en=timezone.now() + timedelta(minutes=60),
        **extra,
    )
    return inscripcion, crear_pago_inicial(inscripcion)


def _firmar(data_id, request_id="req-1", ts="1700000000"):
    manifest = f"id:{str(data_id).lower()};request-id:{request_id};ts:{ts};"
    v1 = hmac.new(SECRETO.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return {"HTTP_X_SIGNATURE": f"ts={ts},v1={v1}", "HTTP_X_REQUEST_ID": request_id}


def _webhook(api_client, escuela, data_id="123", headers=None, tipo="payment"):
    return api_client.post(
        f"/api/v1/pagos/webhook/mercadopago/{escuela.slug}/?data.id={data_id}&type={tipo}",
        {"type": tipo, "data": {"id": data_id}},
        format="json",
        **(headers if headers is not None else _firmar(data_id)),
    )


def _pago_mp(pago, status="approved", monto=None, moneda=None):
    return {
        "status": status,
        "transaction_amount": float(monto if monto is not None else pago.monto),
        "currency_id": moneda or pago.moneda,
        "external_reference": pago.external_reference,
    }


@pytest.fixture
def plan(db):
    plan = PlanPagoFactory(monto_cuota=Decimal("670000"))
    _configurar(plan.edicion.curso.escuela)
    return plan


# ── Firma ─────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_401_and_not_touch_payment_when_signature_is_invalid(api_client, plan):
    _, pago = _inscripcion_pendiente(plan)
    headers = {"HTTP_X_SIGNATURE": "ts=1,v1=deadbeef", "HTTP_X_REQUEST_ID": "req-1"}

    with mock.patch.object(mercadopago_client, "obtener_pago") as obtener:
        respuesta = _webhook(api_client, plan.edicion.curso.escuela, headers=headers)

    assert respuesta.status_code == 401
    obtener.assert_not_called()
    pago.refresh_from_db()
    assert pago.estado == Pago.Estado.PENDIENTE


@pytest.mark.django_db
def test_should_return_401_when_signature_headers_are_missing(api_client, plan):
    respuesta = _webhook(api_client, plan.edicion.curso.escuela, headers={})
    assert respuesta.status_code == 401


@pytest.mark.django_db
def test_should_ignore_non_payment_events_with_valid_signature(api_client, plan):
    with mock.patch.object(mercadopago_client, "obtener_pago") as obtener:
        respuesta = _webhook(api_client, plan.edicion.curso.escuela, tipo="merchant_order")
    assert respuesta.status_code == 200
    obtener.assert_not_called()


# ── Aprobación ────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_confirm_enrollment_when_first_payment_is_approved(api_client, plan):
    inscripcion, pago = _inscripcion_pendiente(plan)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200
    pago.refresh_from_db()
    inscripcion.refresh_from_db()
    assert pago.estado == Pago.Estado.APROBADO
    assert pago.mp_payment_id == "123"
    assert inscripcion.estado == Inscripcion.Estado.CONFIRMADA
    assert inscripcion.confirmada_en is not None


@pytest.mark.django_db
def test_should_do_nothing_more_when_same_webhook_arrives_twice(api_client, plan):
    inscripcion, pago = _inscripcion_pendiente(plan)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        _webhook(api_client, plan.edicion.curso.escuela)
        inscripcion.refresh_from_db()
        confirmada_en = inscripcion.confirmada_en
        respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200
    assert "idempotente" in respuesta.json()["resultado"]
    inscripcion.refresh_from_db()
    assert inscripcion.confirmada_en == confirmada_en
    assert inscripcion.pagos.count() == 1


@pytest.mark.django_db
def test_should_not_confirm_and_warn_school_when_amount_differs(api_client, plan, django_capture_on_commit_callbacks):
    inscripcion, pago = _inscripcion_pendiente(plan)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago, monto=1)):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200
    pago.refresh_from_db()
    inscripcion.refresh_from_db()
    assert pago.estado == Pago.Estado.PENDIENTE
    assert inscripcion.estado == Inscripcion.Estado.PENDIENTE_PAGO
    assert len(mail.outbox) == 1
    assert "monto distinto" in mail.outbox[0].subject


@pytest.mark.django_db
def test_should_not_confirm_when_currency_differs(api_client, plan):
    _, pago = _inscripcion_pendiente(plan)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago, moneda="USD")):
        _webhook(api_client, plan.edicion.curso.escuela)

    pago.refresh_from_db()
    assert pago.estado == Pago.Estado.PENDIENTE


@pytest.mark.django_db
def test_should_confirm_and_warn_school_when_late_payment_finds_no_place(api_client, django_capture_on_commit_callbacks):
    plan = PlanPagoFactory(edicion__cupo=1)
    _configurar(plan.edicion.curso.escuela)
    inscripcion, pago = _inscripcion_pendiente(plan)
    Inscripcion.objects.filter(pk=inscripcion.pk).update(
        estado=Inscripcion.Estado.VENCIDA, reserva_vence_en=timezone.now() - timedelta(minutes=1)
    )
    Pago.objects.filter(pk=pago.pk).update(estado=Pago.Estado.VENCIDO)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)  # ocupó el lugar

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert "sin lugar" in respuesta.json()["resultado"]
    inscripcion.refresh_from_db()
    pago.refresh_from_db()
    assert inscripcion.estado == Inscripcion.Estado.CONFIRMADA
    assert pago.estado == Pago.Estado.APROBADO
    asuntos = [m.subject for m in mail.outbox]
    assert any("sin lugar" in a for a in asuntos)
    assert any("confirmada" in a for a in asuntos)  # a la alumna


@pytest.mark.django_db
def test_should_not_reactivate_expired_enrollment_when_student_already_reenrolled(api_client, plan, django_capture_on_commit_callbacks):
    inscripcion, pago = _inscripcion_pendiente(plan)
    Inscripcion.objects.filter(pk=inscripcion.pk).update(estado=Inscripcion.Estado.VENCIDA)
    InscripcionFactory(plan=plan, alumna=inscripcion.alumna, estado=Inscripcion.Estado.PENDIENTE_PAGO)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200
    inscripcion.refresh_from_db()
    assert inscripcion.estado == Inscripcion.Estado.VENCIDA
    assert len(mail.outbox) == 1


@pytest.mark.django_db
def test_should_reject_payment_when_mercadopago_rejects_it(api_client, plan):
    inscripcion, pago = _inscripcion_pendiente(plan)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago, status="rejected")):
        _webhook(api_client, plan.edicion.curso.escuela)

    pago.refresh_from_db()
    inscripcion.refresh_from_db()
    assert pago.estado == Pago.Estado.RECHAZADO
    assert inscripcion.estado == Inscripcion.Estado.PENDIENTE_PAGO


@pytest.mark.django_db
def test_should_ignore_payment_when_external_reference_is_from_another_school(api_client, plan):
    otra = PlanPagoFactory()
    _, pago_ajeno = _inscripcion_pendiente(otra)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago_ajeno)):
        respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200
    assert "ignorado" in respuesta.json()["resultado"]
    pago_ajeno.refresh_from_db()
    assert pago_ajeno.estado == Pago.Estado.PENDIENTE


@pytest.mark.django_db
def test_should_ignore_payment_when_mercadopago_does_not_know_the_id(api_client, plan):
    error = mercadopago_client.MercadoPagoError("no existe", status_code=404)
    with mock.patch.object(mercadopago_client, "obtener_pago", side_effect=error):
        respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200


@pytest.mark.django_db
def test_should_return_503_so_mercadopago_retries_when_its_api_fails(api_client, plan):
    error = mercadopago_client.MercadoPagoError("caído", status_code=500)
    with mock.patch.object(mercadopago_client, "obtener_pago", side_effect=error):
        respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 503


@pytest.mark.django_db
def test_should_warn_school_when_expired_but_still_pending_reservation_is_paid_without_place(
    api_client, django_capture_on_commit_callbacks
):
    # La reserva venció pero la tarea periódica todavía no la marcó: otra persona
    # ya tomó el lugar. El pago confirma igual, pero no en silencio.
    plan = PlanPagoFactory(edicion__cupo=1)
    _configurar(plan.edicion.curso.escuela)
    inscripcion, pago = _inscripcion_pendiente(plan)
    Inscripcion.objects.filter(pk=inscripcion.pk).update(reserva_vence_en=timezone.now() - timedelta(minutes=1))
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert "sin lugar" in respuesta.json()["resultado"]
    assert any("sin lugar" in m.subject for m in mail.outbox)


@pytest.mark.django_db
def test_should_warn_school_when_an_approved_payment_is_charged_again(
    api_client, plan, django_capture_on_commit_callbacks
):
    _, pago = _inscripcion_pendiente(plan)
    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        _webhook(api_client, plan.edicion.curso.escuela)
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = _webhook(api_client, plan.edicion.curso.escuela, data_id="999", headers=_firmar("999"))

    assert "duplicado" in respuesta.json()["resultado"]
    assert len(mail.outbox) == 1
    pago.refresh_from_db()
    assert pago.mp_payment_id == "123"


@pytest.mark.django_db
def test_should_not_confirm_when_mercadopago_sends_no_amount(api_client, plan):
    _, pago = _inscripcion_pendiente(plan)
    datos = _pago_mp(pago)
    datos["transaction_amount"] = None

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=datos):
        respuesta = _webhook(api_client, plan.edicion.curso.escuela)

    assert respuesta.status_code == 200
    pago.refresh_from_db()
    assert pago.estado == Pago.Estado.PENDIENTE


# ── Cuotas ────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_generate_monthly_installments_when_matricula_is_approved(api_client):
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.MATRICULA_CUOTAS,
        monto_matricula=Decimal("90000"),
        monto_cuota=Decimal("100000"),
        cantidad_cuotas=6,
        fecha_primera_cuota=date(2027, 4, 10),
        dia_vencimiento=10,
    )
    _configurar(plan.edicion.curso.escuela)
    inscripcion, pago = _inscripcion_pendiente(plan)
    assert pago.concepto == Pago.Concepto.MATRICULA

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        _webhook(api_client, plan.edicion.curso.escuela)

    cuotas = list(inscripcion.pagos.filter(concepto=Pago.Concepto.CUOTA).order_by("numero_cuota"))
    assert [c.numero_cuota for c in cuotas] == [1, 2, 3, 4, 5, 6]
    assert cuotas[0].vencimiento == date(2027, 4, 10)
    assert cuotas[1].vencimiento == date(2027, 5, 10)
    assert cuotas[5].vencimiento == date(2027, 9, 10)
    assert all(c.estado == Pago.Estado.PENDIENTE and c.monto == Decimal("100000") for c in cuotas)
    assert all(c.external_reference for c in cuotas)


@pytest.mark.django_db
def test_should_generate_from_second_installment_when_plan_is_only_installments():
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.CUOTAS,
        monto_cuota=Decimal("100000"),
        cantidad_cuotas=3,
        fecha_primera_cuota=date(2027, 1, 31),
        dia_vencimiento=31,
    )
    inscripcion, pago = _inscripcion_pendiente(plan)

    creadas = generar_cuotas(inscripcion)
    generar_cuotas(inscripcion)  # idempotente

    assert [c.numero_cuota for c in creadas] == [2, 3]
    assert inscripcion.pagos.filter(concepto=Pago.Concepto.CUOTA).count() == 3
    # Febrero no tiene 31: vence el último día del mes.
    assert creadas[0].vencimiento == date(2027, 2, 28)


@pytest.mark.django_db
def test_should_not_confirm_enrollment_again_when_an_installment_is_approved(api_client):
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.CUOTAS,
        monto_cuota=Decimal("100000"),
        cantidad_cuotas=3,
        fecha_primera_cuota=date(2027, 4, 10),
        dia_vencimiento=10,
    )
    _configurar(plan.edicion.curso.escuela)
    inscripcion, pago = _inscripcion_pendiente(plan)
    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(pago)):
        _webhook(api_client, plan.edicion.curso.escuela)
    cuota2 = inscripcion.pagos.get(numero_cuota=2)

    with mock.patch.object(mercadopago_client, "obtener_pago", return_value=_pago_mp(cuota2)):
        respuesta = _webhook(api_client, plan.edicion.curso.escuela, data_id="456", headers=_firmar("456"))

    assert respuesta.json()["resultado"] == "cuota aprobada"
    cuota2.refresh_from_db()
    assert cuota2.estado == Pago.Estado.APROBADO
    assert inscripcion.pagos.count() == 3


@pytest.mark.django_db
def test_should_keep_first_installment_date_when_due_day_differs():
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.MATRICULA_CUOTAS,
        monto_matricula=Decimal("90000"),
        monto_cuota=Decimal("100000"),
        cantidad_cuotas=2,
        fecha_primera_cuota=date(2027, 3, 15),
        dia_vencimiento=10,
    )
    inscripcion, _ = _inscripcion_pendiente(plan)

    cuotas = generar_cuotas(inscripcion)

    assert cuotas[0].vencimiento == date(2027, 3, 15)
    assert cuotas[1].vencimiento == date(2027, 4, 10)


# ── Checkout y reintento ──────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_checkout_url_when_enrolling_with_mercadopago_configured(alumna_client, plan):
    preferencia = {"id": "pref-1", "init_point": "https://mp.test/checkout/pref-1"}
    with mock.patch.object(mercadopago_client, "crear_preferencia", return_value=preferencia) as crear:
        respuesta = alumna_client.post("/api/v1/inscripciones/", _datos_inscripcion(plan), format="json")

    assert respuesta.status_code == 201
    assert respuesta.json()["checkout_url"] == "https://mp.test/checkout/pref-1"
    argumentos = crear.call_args.kwargs
    assert argumentos["monto"] == Decimal("670000")
    assert argumentos["expira_en"] is not None
    assert f"/webhook/mercadopago/{plan.edicion.curso.escuela.slug}/" in argumentos["notification_url"]


@pytest.mark.django_db
def test_should_still_create_enrollment_when_mercadopago_fails(alumna_client, plan):
    with mock.patch.object(
        mercadopago_client, "crear_preferencia", side_effect=mercadopago_client.MercadoPagoError("caído")
    ):
        respuesta = alumna_client.post("/api/v1/inscripciones/", _datos_inscripcion(plan), format="json")

    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "pendiente_pago"
    assert respuesta.json()["checkout_url"] is None


@pytest.mark.django_db
def test_should_create_new_checkout_when_retrying_rejected_payment(alumna_client, alumna, plan):
    inscripcion, pago = _inscripcion_pendiente(plan, alumna=alumna)
    Pago.objects.filter(pk=pago.pk).update(estado=Pago.Estado.RECHAZADO, mp_checkout_url="https://viejo")
    preferencia = {"id": "pref-2", "init_point": "https://mp.test/checkout/pref-2"}

    with mock.patch.object(mercadopago_client, "crear_preferencia", return_value=preferencia):
        respuesta = alumna_client.post(f"/api/v1/inscripciones/{inscripcion.pk}/reintentar_pago/")

    assert respuesta.status_code == 200
    assert respuesta.json()["checkout_url"] == "https://mp.test/checkout/pref-2"
    pago.refresh_from_db()
    assert pago.estado == Pago.Estado.PENDIENTE


@pytest.mark.django_db
def test_should_return_same_link_when_retrying_a_payment_that_is_still_pending(alumna_client, alumna, plan):
    inscripcion, pago = _inscripcion_pendiente(plan, alumna=alumna)
    Pago.objects.filter(pk=pago.pk).update(mp_preference_id="pref-1", mp_checkout_url="https://mp.test/pref-1")

    with mock.patch.object(mercadopago_client, "crear_preferencia") as crear:
        respuesta = alumna_client.post(f"/api/v1/inscripciones/{inscripcion.pk}/reintentar_pago/")

    assert respuesta.status_code == 200
    assert respuesta.json()["checkout_url"] == "https://mp.test/pref-1"
    crear.assert_not_called()


@pytest.mark.django_db
def test_should_return_409_when_retrying_with_expired_reservation(alumna_client, alumna, plan):
    inscripcion, _ = _inscripcion_pendiente(plan, alumna=alumna)
    Inscripcion.objects.filter(pk=inscripcion.pk).update(reserva_vence_en=timezone.now() - timedelta(minutes=1))

    respuesta = alumna_client.post(f"/api/v1/inscripciones/{inscripcion.pk}/reintentar_pago/")

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "reserva_vencida"


@pytest.mark.django_db
def test_should_return_404_when_retrying_someone_elses_enrollment(alumna_client, plan):
    inscripcion, _ = _inscripcion_pendiente(plan)

    respuesta = alumna_client.post(f"/api/v1/inscripciones/{inscripcion.pk}/reintentar_pago/")

    assert respuesta.status_code == 404


# ── Expiración ────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_expire_overdue_reservations_when_periodic_task_runs(plan):
    vencida, pago_vencido = _inscripcion_pendiente(plan)
    Inscripcion.objects.filter(pk=vencida.pk).update(reserva_vence_en=timezone.now() - timedelta(minutes=1))
    vigente, _ = _inscripcion_pendiente(plan)

    cantidad = expirar_reservas_vencidas()

    assert cantidad == 1
    vencida.refresh_from_db()
    vigente.refresh_from_db()
    pago_vencido.refresh_from_db()
    assert vencida.estado == Inscripcion.Estado.VENCIDA
    assert pago_vencido.estado == Pago.Estado.VENCIDO
    assert vigente.estado == Inscripcion.Estado.PENDIENTE_PAGO


# ── Helpers ───────────────────────────────────────────────────────────────────


def _datos_inscripcion(plan):
    return {
        "edicion": plan.edicion_id,
        "plan": plan.pk,
        "documento": "30111222",
        "telefono": "+54 9 381 555 0000",
        "pais": "Argentina",
        "provincia_ciudad": "Tucumán",
        "experiencia_previa": "algo",
        "como_nos_conocio": "instagram",
        "acepta_terminos": True,
    }
