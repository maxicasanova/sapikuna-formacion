from django.test import RequestFactory, override_settings
from rest_framework.request import Request
from rest_framework.settings import api_settings
from rest_framework.throttling import ScopedRateThrottle


def _ident(xff, num_proxies):
    request = Request(RequestFactory().post("/", HTTP_X_FORWARDED_FOR=xff, REMOTE_ADDR="172.18.0.5"))
    with override_settings(REST_FRAMEWORK={"NUM_PROXIES": num_proxies}):
        api_settings.reload()
        try:
            return ScopedRateThrottle().get_ident(request)
        finally:
            api_settings.reload()


def test_should_use_real_client_ip_when_behind_two_proxies_and_client_forges_header():
    # El nginx del servidor pisa X-Forwarded-For con la IP real (200.1.1.1) y el
    # nginx del contenedor agrega la suya: lo que mandó el cliente no llega.
    assert _ident("200.1.1.1, 172.18.0.2", num_proxies=2) == "200.1.1.1"


def test_should_ignore_extra_forged_entries_when_header_has_more_hops():
    # Aunque llegara algo adelante, se cuentan 2 saltos desde el final.
    assert _ident("6.6.6.6, 200.1.1.1, 172.18.0.2", num_proxies=2) == "200.1.1.1"


def test_should_set_two_proxies_in_production_settings():
    # Los tests de arriba prueban el comportamiento de DRF con override_settings;
    # este confirma que prod.py (y stage.py, que lo hereda) de verdad fija 2:
    # nginx del host + nginx del contenedor frontend.
    from pathlib import Path

    prod = (Path(__file__).resolve().parents[2] / "config" / "settings" / "prod.py").read_text()
    assert '"NUM_PROXIES": config("NUM_PROXIES", default=2, cast=int)' in prod
