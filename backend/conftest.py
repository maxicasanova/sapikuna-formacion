import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def csrf_client():
    """Cliente que, como el navegador real, exige CSRF en cada método no seguro."""
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def alumna(db):
    from usuarios.tests.factories import UsuarioFactory

    return UsuarioFactory()


@pytest.fixture
def alumna_client(api_client, alumna):
    api_client.force_authenticate(user=alumna)
    return api_client
