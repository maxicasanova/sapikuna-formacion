from decimal import Decimal

import pytest

from escuelas.tests.factories import EdicionFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from pagos.models import Pago

URL = "/api/v1/inscripciones/"


def _datos(plan, **extra):
    datos = {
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
    datos.update(extra)
    return datos


@pytest.mark.django_db
def test_should_reserve_place_and_create_first_payment_when_there_is_place(alumna_client, alumna):
    plan = PlanPagoFactory(monto_cuota=Decimal("670000"))

    respuesta = alumna_client.post(URL, _datos(plan, monto="1"), format="json")

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["estado"] == "pendiente_pago"
    assert datos["reserva_vence_en"] is not None
    inscripcion = Inscripcion.objects.get(pk=datos["id"])
    assert inscripcion.alumna == alumna
    assert inscripcion.documento == "30111222"
    pago = inscripcion.pagos.get()
    # El monto sale del plan, nunca del request.
    assert pago.monto == Decimal("670000")
    assert pago.concepto == Pago.Concepto.PAGO_UNICO
    assert pago.estado == Pago.Estado.PENDIENTE


@pytest.mark.django_db
def test_should_put_on_waiting_list_without_payment_when_there_is_no_place(alumna_client):
    plan = PlanPagoFactory(edicion__cupo=1)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)

    respuesta = alumna_client.post(URL, _datos(plan), format="json")

    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "lista_espera"
    assert respuesta.json()["checkout_url"] is None
    assert not Pago.objects.filter(inscripcion_id=respuesta.json()["id"]).exists()


@pytest.mark.django_db
def test_should_reject_when_enrollment_is_closed(alumna_client):
    plan = PlanPagoFactory(edicion__inscripcion_abierta=False)
    respuesta = alumna_client.post(URL, _datos(plan), format="json")
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "inscripcion_cerrada"


@pytest.mark.django_db
def test_should_reject_when_plan_belongs_to_another_edition(alumna_client):
    plan = PlanPagoFactory()
    otra_edicion = EdicionFactory()
    respuesta = alumna_client.post(URL, _datos(plan, edicion=otra_edicion.pk), format="json")
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "plan_invalido"


@pytest.mark.django_db
def test_should_reject_when_plan_is_inactive(alumna_client):
    plan = PlanPagoFactory(activo=False)
    assert alumna_client.post(URL, _datos(plan), format="json").json()["code"] == "plan_invalido"


@pytest.mark.django_db
def test_should_return_409_when_person_already_has_an_active_enrollment(alumna_client, alumna):
    plan = PlanPagoFactory()
    InscripcionFactory(alumna=alumna, plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO)

    respuesta = alumna_client.post(URL, _datos(plan), format="json")

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "inscripcion_existente"


@pytest.mark.django_db
def test_should_reject_when_terms_are_not_accepted(alumna_client):
    plan = PlanPagoFactory()
    respuesta = alumna_client.post(URL, _datos(plan, acepta_terminos=False), format="json")
    assert respuesta.status_code == 400
    assert "acepta_terminos" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_require_login_when_enrolling(api_client):
    plan = PlanPagoFactory()
    assert api_client.post(URL, _datos(plan), format="json").status_code == 403


@pytest.mark.django_db
def test_should_list_only_own_enrollments_when_requesting_mine(alumna_client, alumna):
    propia = InscripcionFactory(alumna=alumna)
    InscripcionFactory()

    datos = alumna_client.get(URL + "mias/").json()

    assert [i["id"] for i in datos] == [propia.pk]


@pytest.mark.django_db
def test_should_return_404_when_requesting_someone_elses_enrollment(alumna_client):
    ajena = InscripcionFactory()
    assert alumna_client.get(f"{URL}{ajena.pk}/").status_code == 404


@pytest.mark.django_db
def test_should_return_payments_when_requesting_own_enrollment(alumna_client):
    plan = PlanPagoFactory()
    creada = alumna_client.post(URL, _datos(plan), format="json").json()

    datos = alumna_client.get(f"{URL}{creada['id']}/").json()

    assert len(datos["pagos"]) == 1
    assert datos["pagos"][0]["estado"] == "pendiente"


@pytest.mark.django_db
def test_should_allow_enrolling_again_when_own_reservation_has_expired(alumna_client, alumna):
    from datetime import timedelta

    from django.utils import timezone

    plan = PlanPagoFactory()
    vieja = InscripcionFactory(
        alumna=alumna,
        plan=plan,
        estado=Inscripcion.Estado.PENDIENTE_PAGO,
        reserva_vence_en=timezone.now() - timedelta(minutes=1),
    )
    pago_viejo = Pago.objects.create(
        inscripcion=vieja, concepto=Pago.Concepto.PAGO_UNICO, monto=Decimal("1"), moneda="ARS"
    )

    respuesta = alumna_client.post(URL, _datos(plan), format="json")

    assert respuesta.status_code == 201
    vieja.refresh_from_db()
    pago_viejo.refresh_from_db()
    assert vieja.estado == Inscripcion.Estado.VENCIDA
    assert pago_viejo.estado == Pago.Estado.VENCIDO


@pytest.mark.django_db
def test_should_keep_blocking_when_own_reservation_is_still_valid(alumna_client, alumna):
    from datetime import timedelta

    from django.utils import timezone

    plan = PlanPagoFactory()
    InscripcionFactory(
        alumna=alumna,
        plan=plan,
        estado=Inscripcion.Estado.PENDIENTE_PAGO,
        reserva_vence_en=timezone.now() + timedelta(minutes=30),
    )
    assert alumna_client.post(URL, _datos(plan), format="json").status_code == 409
