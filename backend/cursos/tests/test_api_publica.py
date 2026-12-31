from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from cursos.models import PlanPago
from escuelas.tests.factories import EdicionFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion

URL = "/api/v1/publico/ediciones/{}/"


@pytest.mark.django_db
def test_should_return_edition_with_active_plans_when_requested_without_login(api_client):
    edicion = EdicionFactory()
    PlanPagoFactory(edicion=edicion, nombre="Activo")
    PlanPagoFactory(edicion=edicion, nombre="Inactivo", activo=False)

    respuesta = api_client.get(URL.format(edicion.slug))

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert [p["nombre"] for p in datos["planes"]] == ["Activo"]
    assert datos["inscripcion_abierta"] is True
    assert datos["hay_lugar"] is True


@pytest.mark.django_db
def test_should_not_expose_quota_or_enrollments_when_edition_is_public(api_client):
    plan = PlanPagoFactory(edicion__cupo=1)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)

    datos = api_client.get(URL.format(plan.edicion.slug)).json()

    assert "cupo" not in datos
    assert "inscripciones" not in datos
    assert datos["hay_lugar"] is False


@pytest.mark.django_db
def test_should_return_404_when_course_is_not_published(api_client):
    edicion = EdicionFactory(curso__publicado=False)
    assert api_client.get(URL.format(edicion.slug)).status_code == 404


@pytest.mark.django_db
def test_should_report_enrollment_closed_when_closing_date_has_passed(api_client):
    edicion = EdicionFactory(cierre_inscripcion=timezone.now() - timedelta(hours=1))
    assert api_client.get(URL.format(edicion.slug)).json()["inscripcion_abierta"] is False


@pytest.mark.django_db
def test_should_include_plan_total_when_listing_plans(api_client):
    plan = PlanPagoFactory(
        tipo=PlanPago.Tipo.MATRICULA_CUOTAS,
        monto_matricula=Decimal("45000"),
        monto_cuota=Decimal("90000"),
        cantidad_cuotas=8,
        fecha_primera_cuota=timezone.localdate(),
    )
    datos = api_client.get(URL.format(plan.edicion.slug)).json()
    assert Decimal(datos["planes"][0]["total"]) == Decimal("765000")
