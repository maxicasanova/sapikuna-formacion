from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from cursos.models import PlanPago
from escuelas.tests.factories import InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from pagos import mercadopago_client
from pagos.models import ConfiguracionMercadoPago, Pago
from pagos.services import aprobar_pago, generar_cuotas, recordar_vencimientos


def _confirmada_con_cuotas(alumna=None, fecha_primera=date(2027, 4, 10), cuotas=3):
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.MATRICULA_CUOTAS,
        monto_matricula=Decimal("90000"),
        monto_cuota=Decimal("100000"),
        cantidad_cuotas=cuotas,
        fecha_primera_cuota=fecha_primera,
        dia_vencimiento=fecha_primera.day,
    )
    extra = {"alumna": alumna} if alumna else {}
    inscripcion = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA, **extra)
    Pago.objects.create(inscripcion=inscripcion, concepto=Pago.Concepto.MATRICULA, monto=Decimal("90000"),
                        moneda="ARS", estado=Pago.Estado.APROBADO)
    generar_cuotas(inscripcion)
    ConfiguracionMercadoPago.objects.create(
        escuela=plan.edicion.curso.escuela, public_key="pk", access_token="tok", webhook_secret="s"
    )
    return inscripcion


def _url(pago):
    return f"/api/v1/pagos/{pago.pk}/pagar/"


# ── Pagar una cuota ───────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_a_checkout_link_without_expiration_for_an_own_installment(alumna_client, alumna):
    inscripcion = _confirmada_con_cuotas(alumna=alumna)
    cuota = inscripcion.pagos.get(numero_cuota=2)
    preferencia = {"id": "pref-c2", "init_point": "https://mp.test/c2"}

    with mock.patch.object(mercadopago_client, "crear_preferencia", return_value=preferencia) as crear:
        respuesta = alumna_client.post(_url(cuota))

    assert respuesta.status_code == 200
    assert respuesta.json() == {"checkout_url": "https://mp.test/c2"}
    argumentos = crear.call_args.kwargs
    assert argumentos["monto"] == Decimal("100000")  # del plan, nunca del request
    assert argumentos["expira_en"] is None
    assert argumentos["back_url"].endswith(f"/mis-inscripciones?pago={cuota.pk}")


@pytest.mark.django_db
def test_should_return_404_for_someone_elses_installment(alumna_client):
    ajena = _confirmada_con_cuotas().pagos.get(numero_cuota=1)
    assert alumna_client.post(_url(ajena)).status_code == 404


@pytest.mark.django_db
def test_should_return_409_when_the_installment_is_already_paid(alumna_client, alumna):
    cuota = _confirmada_con_cuotas(alumna=alumna).pagos.get(numero_cuota=1)
    Pago.objects.filter(pk=cuota.pk).update(estado=Pago.Estado.APROBADO)
    respuesta = alumna_client.post(_url(cuota))
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "cuota_pagada"


@pytest.mark.django_db
def test_should_return_409_when_the_enrollment_is_cancelled(alumna_client, alumna):
    inscripcion = _confirmada_con_cuotas(alumna=alumna)
    Inscripcion.objects.filter(pk=inscripcion.pk).update(estado=Inscripcion.Estado.CANCELADA)
    respuesta = alumna_client.post(_url(inscripcion.pagos.get(numero_cuota=1)))
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "inscripcion_no_confirmada"


@pytest.mark.django_db
def test_should_return_409_when_the_payment_is_not_an_installment(alumna_client, alumna):
    matricula = _confirmada_con_cuotas(alumna=alumna).pagos.get(concepto=Pago.Concepto.MATRICULA)
    assert alumna_client.post(_url(matricula)).json()["code"] == "no_es_cuota"


@pytest.mark.django_db
def test_should_create_a_new_link_when_the_previous_attempt_was_rejected(alumna_client, alumna):
    cuota = _confirmada_con_cuotas(alumna=alumna).pagos.get(numero_cuota=2)
    Pago.objects.filter(pk=cuota.pk).update(estado=Pago.Estado.RECHAZADO, mp_checkout_url="https://viejo")

    with mock.patch.object(mercadopago_client, "crear_preferencia", return_value={"id": "nueva", "init_point": "https://mp.test/nueva"}):
        respuesta = alumna_client.post(_url(cuota))

    assert respuesta.json()["checkout_url"] == "https://mp.test/nueva"
    cuota.refresh_from_db()
    assert cuota.estado == Pago.Estado.PENDIENTE


@pytest.mark.django_db
def test_should_return_503_when_mercadopago_does_not_answer(alumna_client, alumna):
    cuota = _confirmada_con_cuotas(alumna=alumna).pagos.get(numero_cuota=2)
    with mock.patch.object(mercadopago_client, "crear_preferencia", side_effect=mercadopago_client.MercadoPagoError("caído")):
        respuesta = alumna_client.post(_url(cuota))
    assert respuesta.status_code == 503


@pytest.mark.django_db
def test_should_email_a_receipt_when_an_installment_is_approved(django_capture_on_commit_callbacks):
    inscripcion = _confirmada_con_cuotas()
    cuota = inscripcion.pagos.get(numero_cuota=2)

    with django_capture_on_commit_callbacks(execute=True):
        resultado = aprobar_pago(cuota, {"transaction_amount": 100000.0, "currency_id": "ARS"}, mp_payment_id="777")

    assert resultado == "cuota aprobada"
    constancia = mail.outbox[0]
    assert "recibimos el pago de tu cuota 2" in constancia.subject
    assert "ARS 100.000,00" in constancia.body and "777" in constancia.body


# ── Avisos de vencimiento ─────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_remind_five_days_before_and_only_once(django_capture_on_commit_callbacks):
    inscripcion = _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10))

    with django_capture_on_commit_callbacks(execute=True):
        assert recordar_vencimientos(hoy=date(2027, 4, 4)) == {"recordatorios": 0, "vencidas": 0}
        assert recordar_vencimientos(hoy=date(2027, 4, 5)) == {"recordatorios": 1, "vencidas": 0}
        assert recordar_vencimientos(hoy=date(2027, 4, 6)) == {"recordatorios": 0, "vencidas": 0}

    assert len(mail.outbox) == 1
    assert "tu cuota 1 vence el 10/04" in mail.outbox[0].subject
    assert "/mis-inscripciones" in mail.outbox[0].body
    assert inscripcion.pagos.get(numero_cuota=1).recordatorio_enviado_en is not None


@pytest.mark.django_db
def test_should_warn_once_when_an_installment_is_overdue(django_capture_on_commit_callbacks):
    _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10))

    with django_capture_on_commit_callbacks(execute=True):
        recordar_vencimientos(hoy=date(2027, 4, 10))  # vence hoy: todavía no está vencida
        assert recordar_vencimientos(hoy=date(2027, 4, 11))["vencidas"] == 1
        assert recordar_vencimientos(hoy=date(2027, 4, 12))["vencidas"] == 0

    assert any("está vencida" in m.subject for m in mail.outbox)


@pytest.mark.django_db
def test_should_not_remind_paid_or_cancelled_installments(django_capture_on_commit_callbacks):
    pagada = _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10))
    Pago.objects.filter(inscripcion=pagada, numero_cuota=1).update(estado=Pago.Estado.APROBADO)
    cancelada = _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10))
    Inscripcion.objects.filter(pk=cancelada.pk).update(estado=Inscripcion.Estado.CANCELADA)

    with django_capture_on_commit_callbacks(execute=True):
        assert recordar_vencimientos(hoy=date(2027, 4, 5)) == {"recordatorios": 0, "vencidas": 0}


@pytest.mark.django_db
def test_should_count_overdue_installments_in_the_school_summary():
    from django.contrib.auth.models import Permission
    from rest_framework.test import APIClient

    from usuarios.tests.factories import UsuarioFactory

    hace_un_mes = timezone.localdate() - timedelta(days=31)
    inscripcion = _confirmada_con_cuotas(fecha_primera=hace_un_mes.replace(day=min(hace_un_mes.day, 28)))
    staff = UsuarioFactory()
    staff.user_permissions.add(Permission.objects.get(codename="puede_ver_inscripciones"))
    cliente = APIClient()
    cliente.force_authenticate(user=staff)

    resumen = cliente.get(f"/api/v1/escuela/inscripciones/resumen/?edicion={inscripcion.edicion_id}").json()

    assert resumen["cuotas_vencidas"] >= 1


# ── Regresiones de la revisión ────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_remind_rejected_installments_but_not_cancelled_payments(django_capture_on_commit_callbacks):
    rechazada = _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10), cuotas=1)
    Pago.objects.filter(inscripcion=rechazada, numero_cuota=1).update(estado=Pago.Estado.RECHAZADO)
    cancelada = _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10), cuotas=1)
    Pago.objects.filter(inscripcion=cancelada, numero_cuota=1).update(estado=Pago.Estado.CANCELADO)

    with django_capture_on_commit_callbacks(execute=True):
        assert recordar_vencimientos(hoy=date(2027, 4, 5))["recordatorios"] == 1

    assert [m.to for m in mail.outbox] == [[rechazada.alumna.email]]


@pytest.mark.django_db
def test_should_not_flood_old_overdue_installments_on_the_first_run(django_capture_on_commit_callbacks):
    # Cuotas que vencieron hace más de una semana (por ejemplo, cobradas por fuera).
    _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10), cuotas=3)

    with django_capture_on_commit_callbacks(execute=True):
        resultado = recordar_vencimientos(hoy=date(2027, 6, 20))

    assert resultado["vencidas"] == 0
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_not_warn_about_installments_already_overdue_when_the_student_enrolled(
    django_capture_on_commit_callbacks,
):
    inscripcion = _confirmada_con_cuotas(fecha_primera=date(2027, 4, 10), cuotas=2)
    Inscripcion.objects.filter(pk=inscripcion.pk).update(
        confirmada_en=timezone.make_aware(timezone.datetime(2027, 4, 12, 15, 0))
    )

    with django_capture_on_commit_callbacks(execute=True):
        assert recordar_vencimientos(hoy=date(2027, 4, 13))["vencidas"] == 0  # la 1 venció antes de inscribirse
        assert recordar_vencimientos(hoy=date(2027, 5, 11))["vencidas"] == 1  # la 2 sí


@pytest.mark.django_db
def test_should_not_give_a_link_when_the_installment_was_approved_while_creating_it(alumna_client, alumna):
    cuota = _confirmada_con_cuotas(alumna=alumna).pagos.get(numero_cuota=2)

    def aprobada_mientras_tanto(*args, **kwargs):
        Pago.objects.filter(pk=cuota.pk).update(estado=Pago.Estado.APROBADO)
        return {"id": "pref-tarde", "init_point": "https://mp.test/tarde"}

    with mock.patch.object(mercadopago_client, "crear_preferencia", side_effect=aprobada_mientras_tanto):
        respuesta = alumna_client.post(_url(cuota))

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "cuota_pagada"
    cuota.refresh_from_db()
    assert cuota.mp_checkout_url == ""


@pytest.mark.django_db
def test_should_cancel_rejected_payments_when_the_school_cancels_the_enrollment():
    from inscripciones.panel import cancelar_inscripcion
    from usuarios.tests.factories import UsuarioFactory

    inscripcion = _confirmada_con_cuotas()
    Pago.objects.filter(inscripcion=inscripcion, numero_cuota=1).update(estado=Pago.Estado.RECHAZADO)

    cancelar_inscripcion(inscripcion, usuario=UsuarioFactory())

    assert inscripcion.pagos.get(numero_cuota=1).estado == Pago.Estado.CANCELADO
