import re

import pytest
from django.contrib.auth import authenticate
from django.core import mail
from django.core.cache import cache
from rest_framework.test import APIClient

from usuarios import email_confirmado, google
from usuarios.models import EmailConfirmado, Usuario

from .factories import UsuarioFactory

CLAVE = "clave-Larga-4821"
REGISTRO = {"first_name": "Ana", "last_name": "Paz", "email": "ana@gmail.com", "password": CLAVE}


@pytest.fixture(autouse=True)
def _cache_limpia():
    cache.clear()
    yield
    cache.clear()


def _registrar(django_capture_on_commit_callbacks):
    cliente = APIClient()
    with django_capture_on_commit_callbacks(execute=True):
        assert cliente.post("/api/v1/auth/registro/", REGISTRO, format="json").status_code == 201
    return cliente, re.search(r"#token=(\S+)", mail.outbox[-1].body).group(1)


def _con_google(settings, monkeypatch):
    settings.GOOGLE_CLIENT_ID = "123-abc.apps.googleusercontent.com"
    monkeypatch.setattr(google, "_verificar", lambda c: {"email": "ana@gmail.com", "email_verified": True})
    cliente = APIClient()
    assert cliente.post("/api/v1/auth/google/login/", {"credential": "x"}, format="json").status_code == 200
    return cliente


@pytest.mark.django_db
def test_should_confirm_the_email_when_the_owner_opens_the_link(django_capture_on_commit_callbacks):
    cliente, token = _registrar(django_capture_on_commit_callbacks)
    assert cliente.get("/api/v1/auth/me/").json()["email_confirmado"] is False
    assert cliente.post("/api/v1/auth/email/confirmar/", {"token": token}, format="json").status_code == 200
    assert EmailConfirmado.objects.filter(usuario__email="ana@gmail.com").exists()


@pytest.mark.django_db
def test_should_not_confirm_when_the_link_is_opened_without_that_session(django_capture_on_commit_callbacks):
    _, token = _registrar(django_capture_on_commit_callbacks)
    otra = APIClient()
    otra.force_authenticate(user=UsuarioFactory())
    respuesta = otra.post("/api/v1/auth/email/confirmar/", {"token": token}, format="json")
    assert respuesta.status_code == 400 and respuesta.json()["code"] == "link_de_otra_cuenta"
    assert APIClient().post("/api/v1/auth/email/confirmar/", {"token": token}, format="json").status_code == 403
    assert not EmailConfirmado.objects.exists()


@pytest.mark.django_db
def test_should_reject_a_tampered_link():
    cliente = APIClient()
    cliente.force_authenticate(user=UsuarioFactory())
    respuesta = cliente.post("/api/v1/auth/email/confirmar/", {"token": "cualquiera"}, format="json")
    assert respuesta.status_code == 400 and respuesta.json()["code"] == "link_invalido"


@pytest.mark.django_db
def test_should_lock_out_the_impostor_when_the_owner_enters_with_google(
    settings, monkeypatch, django_capture_on_commit_callbacks
):
    impostora, _ = _registrar(django_capture_on_commit_callbacks)
    duena = _con_google(settings, monkeypatch)

    assert duena.get("/api/v1/auth/me/").status_code == 200
    assert impostora.get("/api/v1/auth/me/").status_code == 403  # su sesión se cerró
    assert authenticate(username="ana@gmail.com", password=CLAVE) is None


@pytest.mark.django_db
def test_should_keep_the_password_when_the_email_was_confirmed(settings, monkeypatch, django_capture_on_commit_callbacks):
    cliente, token = _registrar(django_capture_on_commit_callbacks)
    cliente.post("/api/v1/auth/email/confirmar/", {"token": token}, format="json")
    _con_google(settings, monkeypatch)
    assert authenticate(username="ana@gmail.com", password=CLAVE) is not None


@pytest.mark.django_db
def test_should_ask_to_confirm_again_when_the_email_changes():
    usuario = UsuarioFactory()
    email_confirmado.confirmar(usuario)
    usuario.email = "otro@example.com"
    usuario.save()
    assert not email_confirmado.esta_confirmado(usuario)


@pytest.mark.django_db
def test_should_limit_the_links_per_hour():
    cliente = APIClient()
    cliente.force_authenticate(user=UsuarioFactory())
    estados = [cliente.post("/api/v1/auth/email/reenviar/").status_code for _ in range(4)]
    assert estados == [200, 200, 200, 429]


@pytest.mark.django_db
def test_should_confirm_the_email_when_the_password_is_reset():
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    from usuarios import contrasena

    usuario = UsuarioFactory()
    contrasena.restablecer(
        urlsafe_base64_encode(force_bytes(usuario.pk)), default_token_generator.make_token(usuario), CLAVE
    )
    assert email_confirmado.esta_confirmado(Usuario.objects.get(pk=usuario.pk))


@pytest.mark.django_db(transaction=True)
def test_should_keep_both_sessions_when_entering_with_google_twice_at_once(settings, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connection

    settings.GOOGLE_CLIENT_ID = "123-abc.apps.googleusercontent.com"
    UsuarioFactory(email="ana@gmail.com")
    barrera = Barrier(2)
    original = google._puede_entrar_con_google

    def esperar(*args):
        barrera.wait(timeout=10)  # los dos ya leyeron la cuenta con contraseña
        return original(*args)

    monkeypatch.setattr(google, "_verificar", lambda c: {"email": "ana@gmail.com", "email_verified": True})
    monkeypatch.setattr(google, "_puede_entrar_con_google", esperar)

    def entrar(_):
        try:
            cliente = APIClient()
            assert cliente.post("/api/v1/auth/google/login/", {"credential": "x"}, format="json").status_code == 200
            return cliente
        finally:
            connection.close()

    with ThreadPoolExecutor(2) as hilos:
        clientes = list(hilos.map(entrar, range(2)))
    assert [c.get("/api/v1/auth/me/").status_code for c in clientes] == [200, 200]
