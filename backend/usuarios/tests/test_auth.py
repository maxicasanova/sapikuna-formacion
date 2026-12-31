import pytest
from rest_framework.test import APIClient

from usuarios.models import Usuario
from usuarios.tests.factories import UsuarioFactory

CLAVE = "clave-de-prueba-123"
DATOS_REGISTRO = {
    "first_name": "Ana",
    "last_name": "Pérez",
    "email": "Ana.Perez@Ejemplo.com",
    "password": "una-clave-bastante-larga",
}


def _csrf(client):
    """Pide la cookie CSRF como lo hace el frontend y devuelve el token."""
    client.get("/api/v1/auth/csrf/")
    return client.cookies["csrftoken"].value


@pytest.mark.django_db
def test_should_create_account_and_open_session_when_registering(csrf_client):
    token = _csrf(csrf_client)
    respuesta = csrf_client.post("/api/v1/auth/registro/", DATOS_REGISTRO, format="json", HTTP_X_CSRFTOKEN=token)
    assert respuesta.status_code == 201
    assert respuesta.json()["email"] == "ana.perez@ejemplo.com"
    assert csrf_client.get("/api/v1/auth/me/").status_code == 200


@pytest.mark.django_db
def test_should_reject_registration_when_csrf_token_is_missing(csrf_client):
    respuesta = csrf_client.post("/api/v1/auth/registro/", DATOS_REGISTRO, format="json")
    assert respuesta.status_code == 403
    assert respuesta.json()["code"] == "csrf_invalido"
    assert not Usuario.objects.exists()


@pytest.mark.django_db
def test_should_reject_registration_when_email_already_exists_with_other_case(csrf_client):
    UsuarioFactory(email="ana.perez@ejemplo.com")
    token = _csrf(csrf_client)
    respuesta = csrf_client.post("/api/v1/auth/registro/", DATOS_REGISTRO, format="json", HTTP_X_CSRFTOKEN=token)
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "validacion"
    assert "email" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_reject_registration_when_password_is_weak(csrf_client):
    token = _csrf(csrf_client)
    datos = {**DATOS_REGISTRO, "password": "123"}
    respuesta = csrf_client.post("/api/v1/auth/registro/", datos, format="json", HTTP_X_CSRFTOKEN=token)
    assert respuesta.status_code == 400


@pytest.mark.django_db
def test_should_log_in_when_credentials_are_valid_regardless_of_email_case(csrf_client):
    UsuarioFactory(email="maria@ejemplo.com")
    token = _csrf(csrf_client)
    respuesta = csrf_client.post(
        "/api/v1/auth/login/",
        {"email": "MARIA@ejemplo.com", "password": CLAVE},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["email"] == "maria@ejemplo.com"


@pytest.mark.django_db
def test_should_return_invalid_credentials_code_when_password_is_wrong(csrf_client):
    UsuarioFactory(email="maria@ejemplo.com")
    token = _csrf(csrf_client)
    respuesta = csrf_client.post(
        "/api/v1/auth/login/",
        {"email": "maria@ejemplo.com", "password": "otra"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "credenciales_invalidas"


@pytest.mark.django_db
def test_should_deny_me_when_not_logged_in(api_client):
    assert api_client.get("/api/v1/auth/me/").status_code == 403


@pytest.mark.django_db
def test_should_close_session_when_logging_out(alumna_client):
    assert alumna_client.post("/api/v1/auth/logout/").status_code == 204


@pytest.mark.django_db
def test_should_expose_a_permissions_dict_in_me(alumna_client):
    datos = alumna_client.get("/api/v1/auth/me/").json()
    assert isinstance(datos["permisos"], dict)


@pytest.mark.django_db
def test_should_expose_the_superuser_flag_in_me_when_the_user_is_superuser(api_client):
    admin = Usuario.objects.create_superuser("admin@ejemplo.com", "una-clave-bastante-larga")
    api_client.force_login(admin)
    assert api_client.get("/api/v1/auth/me/").json()["is_superuser"] is True


@pytest.mark.django_db
def test_should_not_flag_superuser_in_me_when_the_user_is_a_regular_student(alumna_client):
    assert alumna_client.get("/api/v1/auth/me/").json()["is_superuser"] is False


@pytest.mark.django_db
def test_should_use_email_as_login_field_when_creating_superuser():
    admin = Usuario.objects.create_superuser("Admin@Ejemplo.com", "una-clave-bastante-larga")
    assert admin.email == "admin@ejemplo.com"
    assert admin.is_staff and admin.is_superuser


@pytest.mark.django_db
def test_should_return_409_when_email_is_taken_between_validation_and_insert():
    from usuarios.serializers import RegistroSerializer

    serializer = RegistroSerializer(data=DATOS_REGISTRO)
    assert serializer.is_valid()
    # Simula que otra persona se registró con el mismo email justo después de validar.
    UsuarioFactory(email="ana.perez@ejemplo.com")
    from core.exceptions import ErrorDeNegocio

    with pytest.raises(ErrorDeNegocio) as error:
        serializer.save()
    assert error.value.get_codes() == "email_existente"


@pytest.mark.django_db
def test_should_keep_the_name_in_one_line_when_it_has_line_breaks():
    datos = {"first_name": "Ana\n\nMaría", "last_name": "Paz\t", "email": "ana@example.com", "password": "clave-Larga-4821"}
    assert APIClient().post("/api/v1/auth/registro/", datos, format="json").status_code == 201
    usuario = Usuario.objects.get(email="ana@example.com")
    assert (usuario.first_name, usuario.last_name) == ("Ana María", "Paz")
