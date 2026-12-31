import pytest
from django.core.checks import Error
from django.test import override_settings
from django.urls import clear_url_caches

from core.checks import PLACEHOLDER_SECRET_KEY, verificar_secretos_no_son_placeholders


def _recargar_urls():
    import importlib

    import config.urls

    clear_url_caches()
    importlib.reload(config.urls)


@pytest.mark.django_db
def test_should_answer_ok_when_health_is_requested(api_client):
    respuesta = api_client.get("/api/v1/health/")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}


@pytest.mark.django_db
def test_should_require_login_for_api_docs_when_they_are_exposed(api_client):
    assert api_client.get("/api/schema/").status_code == 403


@pytest.mark.django_db
def test_should_not_register_api_docs_when_exposure_is_disabled(api_client):
    with override_settings(EXPONER_DOCS_API=False):
        _recargar_urls()
        try:
            assert api_client.get("/api/schema/").status_code == 404
            assert api_client.get("/api/docs/").status_code == 404
        finally:
            pass
    _recargar_urls()


def test_should_fail_checks_when_secret_key_is_the_placeholder_and_debug_is_off():
    with override_settings(DEBUG=False, SECRET_KEY=PLACEHOLDER_SECRET_KEY):
        errores = verificar_secretos_no_son_placeholders(None)
    assert any(isinstance(e, Error) and e.id == "core.E001" for e in errores)


def test_should_pass_checks_when_debug_is_on():
    with override_settings(DEBUG=True, SECRET_KEY=PLACEHOLDER_SECRET_KEY):
        assert verificar_secretos_no_son_placeholders(None) == []
