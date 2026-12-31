from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core import mail
from django.utils import timezone

from cursos.models import PlanPago
from escuelas.tests.factories import InscripcionFactory, PlanPagoFactory
from inscripciones import emails
from inscripciones.models import Inscripcion
from pagos import mercadopago_client
from pagos.models import ConfiguracionMercadoPago
from pagos.services import aprobar_pago, crear_pago_inicial

URL = "/api/v1/inscripciones/"


def _datos(plan):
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


@pytest.mark.django_db
def test_should_email_payment_link_and_deadline_when_place_is_reserved(
    alumna_client, alumna, django_capture_on_commit_callbacks
):
    plan = PlanPagoFactory(edicion__curso__escuela__nombre="Sapikuna — Taller & Estudio")
    ConfiguracionMercadoPago.objects.create(
        escuela=plan.edicion.curso.escuela, public_key="pk", access_token="tok", webhook_secret="s"
    )
    preferencia = {"id": "pref-1", "init_point": "https://mp.test/pref-1"}

    with mock.patch.object(mercadopago_client, "crear_preferencia", return_value=preferencia):
        with django_capture_on_commit_callbacks(execute=True):
            alumna_client.post(URL, _datos(plan), format="json")

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.to == [alumna.email]
    assert email.subject.startswith("Sapikuna — Taller & Estudio:")
    assert "Sapikuna — Taller & Estudio" in email.body  # texto plano: sin &amp;
    assert "(hora de Argentina)" in email.body
    assert "https://mp.test/pref-1" in email.body
    assert "reservado hasta el" in email.body
    assert email.reply_to == [plan.edicion.curso.escuela.email_contacto]


@pytest.mark.django_db
def test_should_email_link_to_platform_when_mercadopago_is_not_available(
    alumna_client, django_capture_on_commit_callbacks
):
    plan = PlanPagoFactory()  # sin configuración de Mercado Pago

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = alumna_client.post(URL, _datos(plan), format="json")

    assert f"/inscripciones/{respuesta.json()['id']}/resultado" in mail.outbox[0].body


@pytest.mark.django_db
def test_should_email_waiting_list_when_there_is_no_place(alumna_client, django_capture_on_commit_callbacks):
    plan = PlanPagoFactory(edicion__cupo=1)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)

    with django_capture_on_commit_callbacks(execute=True):
        alumna_client.post(URL, _datos(plan), format="json")

    assert len(mail.outbox) == 1
    assert "lista de espera" in mail.outbox[0].subject


@pytest.mark.django_db
def test_should_not_email_when_enrollment_is_rejected(alumna_client, alumna, django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan, alumna=alumna, estado=Inscripcion.Estado.CONFIRMADA)

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = alumna_client.post(URL, _datos(plan), format="json")

    assert respuesta.status_code == 409
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_email_student_and_school_with_upcoming_installments_when_confirmed(
    django_capture_on_commit_callbacks,
):
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.MATRICULA_CUOTAS,
        nombre="Matrícula + 2 cuotas",
        monto_matricula=Decimal("90000"),
        monto_cuota=Decimal("100000"),
        cantidad_cuotas=2,
        fecha_primera_cuota=date(2027, 4, 10),
        dia_vencimiento=10,
    )
    inscripcion = InscripcionFactory(
        plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=timezone.now() + timedelta(hours=1)
    )
    pago = crear_pago_inicial(inscripcion)
    pago_mp = {"status": "approved", "transaction_amount": 90000.0, "currency_id": "ARS"}

    with django_capture_on_commit_callbacks(execute=True):
        aprobar_pago(pago, pago_mp, mp_payment_id="1")

    a_la_alumna = next(m for m in mail.outbox if m.to == [inscripcion.alumna.email])
    assert "confirmada" in a_la_alumna.subject
    assert "Matrícula + 2 cuotas" in a_la_alumna.body
    assert "ARS 90.000,00" in a_la_alumna.body
    assert "Cuota 1: ARS 100.000,00, vence el 10/04/2027" in a_la_alumna.body
    assert "Cuota 2: ARS 100.000,00, vence el 10/05/2027" in a_la_alumna.body
    a_la_escuela = next(m for m in mail.outbox if m.to == [plan.edicion.curso.escuela.email_contacto])
    assert "Nueva inscripción confirmada" in a_la_escuela.subject
    assert inscripcion.alumna.email in a_la_escuela.body


@pytest.mark.django_db
def test_should_email_payment_link_when_a_place_is_released(django_capture_on_commit_callbacks):
    inscripcion = InscripcionFactory(
        estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=timezone.now() + timedelta(hours=1)
    )

    with django_capture_on_commit_callbacks(execute=True):
        emails.lugar_liberado(inscripcion, "https://mp.test/pref-9")

    assert "se liberó un lugar" in mail.outbox[0].subject
    assert "https://mp.test/pref-9" in mail.outbox[0].body


@pytest.mark.django_db
def test_should_not_send_email_when_transaction_is_rolled_back(django_capture_on_commit_callbacks):
    from django.db import transaction

    inscripcion = InscripcionFactory()
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        with pytest.raises(RuntimeError):
            with transaction.atomic():
                emails.lista_de_espera(inscripcion)
                raise RuntimeError("rollback")

    assert callbacks == []
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_create_enrollment_even_when_email_queue_is_down(alumna_client, django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()

    with mock.patch("inscripciones.emails.enviar_email.delay", side_effect=ConnectionError("redis caído")):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = alumna_client.post(URL, _datos(plan), format="json")

    assert respuesta.status_code == 201
    assert Inscripcion.objects.filter(pk=respuesta.json()["id"]).exists()


@pytest.mark.django_db
def test_should_confirm_payment_even_when_email_queue_is_down(django_capture_on_commit_callbacks):
    inscripcion = InscripcionFactory(
        estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=timezone.now() + timedelta(hours=1)
    )
    pago = crear_pago_inicial(inscripcion)
    pago_mp = {"status": "approved", "transaction_amount": float(pago.monto), "currency_id": pago.moneda}

    with mock.patch("inscripciones.emails.enviar_email.delay", side_effect=ConnectionError("redis caído")):
        with django_capture_on_commit_callbacks(execute=True):
            resultado = aprobar_pago(pago, pago_mp, mp_payment_id="1")

    assert resultado == "confirmada"
    inscripcion.refresh_from_db()
    assert inscripcion.estado == Inscripcion.Estado.CONFIRMADA
