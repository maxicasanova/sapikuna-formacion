import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from usuarios import google
from usuarios.email_confirmado import confirmar
from usuarios.models import Usuario

from .factories import UsuarioFactory

URL = "/api/v1/auth/google/login/"
CLIENT_ID = "123-abc.apps.googleusercontent.com"


@pytest.fixture(autouse=True)
def _google(settings, monkeypatch):
    settings.GOOGLE_CLIENT_ID = CLIENT_ID
    cache.clear()
    yield
    cache.clear()


def _token_de(monkeypatch, **datos):
    """Simula que Google verificó el token y devolvió estos datos."""
    base = {"email": "ana@gmail.com", "email_verified": True, "given_name": "Ana", "family_name": "Pérez"}
    monkeypatch.setattr(google, "_verificar", lambda credencial: {**base, **datos})


def _entrar(cliente=None):
    return (cliente or APIClient()).post(URL, {"credential": "token-de-google"}, format="json")


@pytest.mark.django_db
def test_should_create_an_account_without_password_and_log_in_when_the_email_is_new(monkeypatch):
    _token_de(monkeypatch)
    cliente = APIClient()

    respuesta = _entrar(cliente)

    assert respuesta.status_code == 201
    usuario = Usuario.objects.get(email="ana@gmail.com")
    assert (usuario.first_name, usuario.last_name) == ("Ana", "Pérez")
    assert not usuario.has_usable_password()
    assert cliente.get("/api/v1/auth/me/").json()["email"] == "ana@gmail.com"


@pytest.mark.django_db
def test_should_log_into_the_same_account_when_the_email_already_exists_with_a_password(monkeypatch):
    existente = UsuarioFactory(email="ana@gmail.com")
    confirmar(existente)
    _token_de(monkeypatch, email="Ana@Gmail.com")
    cliente = APIClient()

    respuesta = _entrar(cliente)

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == existente.pk
    assert Usuario.objects.count() == 1
    existente.refresh_from_db()
    assert existente.has_usable_password()  # la contraseña sigue sirviendo


@pytest.mark.django_db
def test_should_log_into_the_same_account_when_the_school_created_it_without_password(monkeypatch):
    existente = Usuario.objects.create_user(email="bea@estudio.com.ar")
    existente.set_unusable_password()
    existente.save()
    _token_de(monkeypatch, email="bea@estudio.com.ar")

    respuesta = _entrar()

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == existente.pk


@pytest.mark.django_db
def test_should_link_a_workspace_account_when_google_manages_the_domain(monkeypatch):
    existente = UsuarioFactory(email="marisa@sapikuna.com")
    _token_de(monkeypatch, email="marisa@sapikuna.com", hd="sapikuna.com")

    assert _entrar().json()["id"] == existente.pk


@pytest.mark.django_db
def test_should_ask_for_the_password_when_google_does_not_manage_the_email_and_the_account_has_one(monkeypatch):
    UsuarioFactory(email="caro@hotmail.com")
    _token_de(monkeypatch, email="caro@hotmail.com")
    cliente = APIClient()

    respuesta = _entrar(cliente)

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "google_usar_contrasena"
    assert cliente.get("/api/v1/auth/me/").status_code == 403


@pytest.mark.django_db
def test_should_reject_when_google_says_the_email_is_not_verified(monkeypatch):
    _token_de(monkeypatch, email_verified=False)

    respuesta = _entrar()

    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "google_email_no_verificado"
    assert not Usuario.objects.exists()


@pytest.mark.django_db
def test_should_reject_when_the_token_does_not_verify(monkeypatch):
    def falla(credencial):
        raise ValueError("Wrong recipient")

    monkeypatch.setattr(google, "_verificar", falla)

    respuesta = _entrar()

    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "google_invalido"


@pytest.mark.django_db
def test_should_not_log_in_when_the_account_is_inactive(monkeypatch):
    UsuarioFactory(email="ana@gmail.com", is_active=False)
    _token_de(monkeypatch)

    assert _entrar().status_code == 403


@pytest.mark.django_db
def test_should_return_404_and_hide_the_button_when_google_is_not_configured(settings, monkeypatch):
    settings.GOOGLE_CLIENT_ID = ""
    _token_de(monkeypatch)

    assert _entrar().status_code == 404
    assert APIClient().get("/api/v1/auth/google/").json() == {"habilitado": False, "client_id": None}


@pytest.mark.django_db
def test_should_expose_only_the_public_client_id_when_configured():
    assert APIClient().get("/api/v1/auth/google/").json() == {"habilitado": True, "client_id": CLIENT_ID}


@pytest.mark.django_db
def test_should_reject_the_login_when_the_csrf_token_is_missing(monkeypatch):
    _token_de(monkeypatch)

    respuesta = _entrar(APIClient(enforce_csrf_checks=True))

    assert respuesta.status_code == 403
    assert not Usuario.objects.exists()


def test_should_check_the_audience_against_our_client_id_when_verifying(settings, monkeypatch):
    settings.GOOGLE_CLIENT_ID = CLIENT_ID
    llamadas = []
    monkeypatch.setattr(google.id_token, "verify_oauth2_token", lambda token, req, audiencia: llamadas.append(audiencia) or {})

    google._verificar("token")

    assert llamadas == [CLIENT_ID]


@pytest.mark.django_db
def test_should_answer_503_when_google_cannot_be_reached(monkeypatch):
    from google.auth import exceptions

    def sin_red(credencial):
        raise exceptions.TransportError("timeout")

    monkeypatch.setattr(google, "_verificar", sin_red)

    respuesta = _entrar()

    assert respuesta.status_code == 503
    assert respuesta.json()["code"] == "google_no_disponible"


@pytest.mark.django_db
def test_should_reject_with_400_when_the_issuer_is_wrong(monkeypatch):
    from google.auth import exceptions

    def emisor_malo(credencial):
        raise exceptions.GoogleAuthError("Wrong issuer")

    monkeypatch.setattr(google, "_verificar", emisor_malo)

    assert _entrar().status_code == 400


@pytest.mark.django_db
def test_should_ask_for_the_password_when_a_panel_account_without_password_has_an_email_google_does_not_manage(monkeypatch):
    from django.contrib.auth.models import Permission

    staff = Usuario.objects.create_user(email="admin@estudio.com.ar")
    staff.set_unusable_password()
    staff.save()
    staff.user_permissions.add(Permission.objects.get(codename="puede_ver_inscripciones"))
    _token_de(monkeypatch, email="admin@estudio.com.ar")

    respuesta = _entrar()

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "google_usar_contrasena"


def test_should_use_a_short_timeout_when_fetching_googles_keys():
    sesion = google._SesionConTimeout()
    llamadas = []
    import requests as req

    original = req.Session.request
    req.Session.request = lambda self, *a, **k: llamadas.append(k.get("timeout"))
    try:
        sesion.request("GET", "https://www.googleapis.com/oauth2/v1/certs")
    finally:
        req.Session.request = original

    assert llamadas == [google.TIMEOUT_GOOGLE_SEGUNDOS]


@pytest.mark.django_db
@pytest.mark.parametrize("tipo", ["staff", "permiso", "grupo"])
def test_should_keep_the_password_when_a_panel_account_enters_with_google_without_a_confirmed_email(monkeypatch, tipo):
    from django.contrib.auth import authenticate
    from django.contrib.auth.models import Group, Permission

    cuenta = Usuario.objects.create_user(email="marisa@gmail.com", password="clave-Larga-4821")
    if tipo == "staff":
        cuenta.is_staff = True
        cuenta.save()
    elif tipo == "permiso":
        cuenta.user_permissions.add(Permission.objects.get(codename="puede_ver_inscripciones"))
    else:
        cuenta.groups.add(Group.objects.create(name="Escuela"))
    _token_de(monkeypatch, email="marisa@gmail.com")

    respuesta = _entrar()

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == cuenta.pk
    assert authenticate(username="marisa@gmail.com", password="clave-Larga-4821") is not None
