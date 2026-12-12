from unittest import mock

import pytest
from django.core import mail

from arrepentimientos.models import SolicitudArrepentimiento
from escuelas.tests.factories import EscuelaFactory

URL = "/api/v1/publico/arrepentimiento/"


@pytest.fixture(autouse=True)
def limpiar_limites():
    """El límite por IP vive en el cache (Redis en CI): cada test arranca de cero."""
    from django.core.cache import cache

    cache.clear()
    yield
    cache.clear()


def _datos(escuela, **extra):
    datos = {
        "escuela": escuela.slug,
        "nombre": "Rosa Paz",
        "email": "rosa@ejemplo.com",
        "documento": "30111222",
        "referencia": "Diplomatura 2027, inscripción #33",
        "motivo": "Cambié de planes",
    }
    datos.update(extra)
    return datos


@pytest.mark.django_db
def test_should_register_request_without_account_and_return_identification_code(
    api_client, django_capture_on_commit_callbacks
):
    escuela = EscuelaFactory(nombre="Sapikuna", email_contacto="escuela@sapikuna.test")

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = api_client.post(URL, _datos(escuela), format="json")

    assert respuesta.status_code == 201
    codigo = respuesta.json()["codigo"]
    assert codigo.startswith("ARR-")
    solicitud = SolicitudArrepentimiento.objects.get(codigo=codigo)
    assert solicitud.usuario is None
    constancia = next(m for m in mail.outbox if m.to == ["rosa@ejemplo.com"])
    assert codigo in constancia.subject and codigo in constancia.body
    # La constancia no repite texto libre de quien envió el formulario.
    assert "Rosa Paz" not in constancia.body and "inscripción #33" not in constancia.body
    a_la_escuela = next(m for m in mail.outbox if m.to == ["escuela@sapikuna.test"])
    assert "30111222" in a_la_escuela.body
    assert a_la_escuela.reply_to == ["rosa@ejemplo.com"]


@pytest.mark.django_db
def test_should_link_the_user_when_logged_in(alumna_client, alumna):
    escuela = EscuelaFactory()
    respuesta = alumna_client.post(URL, _datos(escuela), format="json")
    assert SolicitudArrepentimiento.objects.get(codigo=respuesta.json()["codigo"]).usuario == alumna


@pytest.mark.django_db
def test_should_give_unique_codes_to_each_request(api_client):
    escuela = EscuelaFactory()
    codigos = {api_client.post(URL, _datos(escuela), format="json").json()["codigo"] for _ in range(3)}
    assert len(codigos) == 3


@pytest.mark.django_db
def test_should_return_400_when_required_data_is_missing(api_client):
    escuela = EscuelaFactory()
    respuesta = api_client.post(URL, _datos(escuela, email="no-es-email", referencia=""), format="json")
    assert respuesta.status_code == 400
    assert set(respuesta.json()["errors"]) >= {"email", "referencia"}
    assert not SolicitudArrepentimiento.objects.exists()


@pytest.mark.django_db
def test_should_return_404_when_school_does_not_exist_or_is_inactive(api_client):
    inactiva = EscuelaFactory(activa=False)
    assert api_client.post(URL, _datos(inactiva), format="json").status_code == 404


@pytest.mark.django_db
def test_should_require_csrf_like_the_browser(csrf_client):
    escuela = EscuelaFactory()
    respuesta = csrf_client.post(URL, _datos(escuela), format="json")
    assert respuesta.status_code == 403


@pytest.mark.django_db
def test_should_keep_the_request_when_email_queue_is_down(api_client, django_capture_on_commit_callbacks):
    escuela = EscuelaFactory()
    with mock.patch("arrepentimientos.services.enviar_email.delay", side_effect=ConnectionError("redis caído")):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = api_client.post(URL, _datos(escuela), format="json")
    assert respuesta.status_code == 201
    assert SolicitudArrepentimiento.objects.count() == 1


@pytest.mark.django_db
def test_should_stop_sending_receipts_to_the_same_email_after_three_per_day_but_keep_registering(
    api_client, django_capture_on_commit_callbacks
):
    escuela = EscuelaFactory(email_contacto="escuela@sapikuna.test")
    with mock.patch("arrepentimientos.views.LimiteArrepentimiento.allow_request", return_value=True):
        with django_capture_on_commit_callbacks(execute=True):
            for _ in range(5):
                assert api_client.post(URL, _datos(escuela), format="json").status_code == 201

    assert SolicitudArrepentimiento.objects.count() == 5
    assert len([m for m in mail.outbox if m.to == ["rosa@ejemplo.com"]]) == 3
    assert len([m for m in mail.outbox if m.to == ["escuela@sapikuna.test"]]) == 5


@pytest.mark.django_db
def test_should_limit_requests_per_ip_without_sharing_the_login_limit(api_client):
    escuela = EscuelaFactory()
    codigos = [api_client.post(URL, _datos(escuela, email=f"p{i}@ejemplo.com"), format="json").status_code for i in range(11)]
    assert codigos[:10] == [201] * 10
    assert codigos[10] == 429


def test_should_match_the_school_slug_used_by_the_frontend():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[3]
    sitio = (raiz / "frontend" / "src" / "config" / "sitio.js").read_text()
    seed = (raiz / "backend" / "escuelas" / "management" / "commands" / "seed_sapikuna.py").read_text()
    assert 'export const ESCUELA = "sapikuna";' in sitio
    assert 'slug="sapikuna"' in seed
