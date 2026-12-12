import re

import pytest
from django.core import mail
from django.core.cache import cache

from usuarios.tests.factories import UsuarioFactory

OLVIDE = "/api/v1/auth/contrasena/olvide/"
RESTABLECER = "/api/v1/auth/contrasena/restablecer/"
LOGIN = "/api/v1/auth/login/"


@pytest.fixture(autouse=True)
def limpiar_limites():
    cache.clear()
    yield
    cache.clear()


def _link(email):
    cuerpo = next(m.body for m in mail.outbox if m.to == [email])
    uid, token = re.search(r"uid=([^&\s]+)&token=([^\s]+)", cuerpo).groups()
    return uid, token


@pytest.mark.django_db
def test_should_send_a_one_time_link_and_allow_a_new_password(api_client):
    usuario = UsuarioFactory(email="rosa@ejemplo.com")

    respuesta = api_client.post(OLVIDE, {"email": "ROSA@ejemplo.com"}, format="json")
    assert respuesta.status_code == 200
    uid, token = _link("rosa@ejemplo.com")

    respuesta = api_client.post(RESTABLECER, {"uid": uid, "token": token, "password": "telar-nuevo-2027"}, format="json")
    assert respuesta.status_code == 200
    assert api_client.post(LOGIN, {"email": usuario.email, "password": "telar-nuevo-2027"}, format="json").status_code == 200

    # El mismo link no sirve dos veces.
    repetido = api_client.post(RESTABLECER, {"uid": uid, "token": token, "password": "otra-clave-2028"}, format="json")
    assert repetido.status_code == 400
    assert repetido.json()["code"] == "link_invalido"


@pytest.mark.django_db
def test_should_answer_the_same_whether_or_not_the_account_exists(api_client):
    UsuarioFactory(email="existe@ejemplo.com")

    con_cuenta = api_client.post(OLVIDE, {"email": "existe@ejemplo.com"}, format="json")
    sin_cuenta = api_client.post(OLVIDE, {"email": "no-existe@ejemplo.com"}, format="json")

    assert con_cuenta.status_code == sin_cuenta.status_code == 200
    assert con_cuenta.json() == sin_cuenta.json()
    assert [m.to for m in mail.outbox] == [["existe@ejemplo.com"]]


@pytest.mark.django_db
def test_should_not_send_a_link_to_an_inactive_account(api_client):
    UsuarioFactory(email="baja@ejemplo.com", is_active=False)
    api_client.post(OLVIDE, {"email": "baja@ejemplo.com"}, format="json")
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_reject_a_tampered_token(api_client):
    UsuarioFactory(email="rosa@ejemplo.com")
    api_client.post(OLVIDE, {"email": "rosa@ejemplo.com"}, format="json")
    uid, token = _link("rosa@ejemplo.com")

    respuesta = api_client.post(RESTABLECER, {"uid": uid, "token": token + "x", "password": "telar-nuevo-2027"}, format="json")
    basura = api_client.post(RESTABLECER, {"uid": "@@@", "token": "nada", "password": "telar-nuevo-2027"}, format="json")

    assert respuesta.status_code == 400 and basura.status_code == 400


@pytest.mark.django_db
def test_should_apply_password_rules_when_resetting(api_client):
    UsuarioFactory(email="rosa@ejemplo.com")
    api_client.post(OLVIDE, {"email": "rosa@ejemplo.com"}, format="json")
    uid, token = _link("rosa@ejemplo.com")

    respuesta = api_client.post(RESTABLECER, {"uid": uid, "token": token, "password": "123"}, format="json")

    assert respuesta.status_code == 400
    assert "password" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_require_csrf_like_the_browser(csrf_client):
    assert csrf_client.post(OLVIDE, {"email": "x@ejemplo.com"}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_limit_requests_per_ip(api_client):
    estados = [api_client.post(OLVIDE, {"email": f"p{i}@ejemplo.com"}, format="json").status_code for i in range(11)]
    assert estados[:10] == [200] * 10 and estados[10] == 429
