import pytest
from django.core.cache import cache

from core.limites import LimiteAdmin
from usuarios.tests.factories import UsuarioFactory


@pytest.fixture(autouse=True)
def _cache_limpia():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_should_return_429_when_the_admin_login_is_tried_too_many_times(client, monkeypatch):
    monkeypatch.setattr(LimiteAdmin, "rate", "3/hour")
    datos = {"username": "nadie@example.com", "password": "mala"}
    assert [client.post("/admin/login/", datos).status_code for _ in range(4)] == [200, 200, 200, 429]
    assert client.get("/admin/login/").status_code == 200


@pytest.mark.django_db
def test_should_still_log_into_the_admin_when_the_password_is_right(client):
    usuario = UsuarioFactory(is_staff=True, is_superuser=True)
    usuario.set_password("clave-Larga-4821")
    usuario.save()
    respuesta = client.post("/admin/login/?next=/admin/", {"username": usuario.email, "password": "clave-Larga-4821"})
    assert respuesta.status_code == 302 and respuesta["Location"] == "/admin/"
