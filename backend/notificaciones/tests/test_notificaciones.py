from datetime import timedelta

import pytest
from django.contrib.auth.models import Group, Permission
from django.utils import timezone
from rest_framework.test import APIClient

from notificaciones.models import Notificacion
from notificaciones.services import borrar_viejas, equipo_con_permiso, notificar
from usuarios.tests.factories import UsuarioFactory

URL = "/api/v1/notificaciones/"


def _cliente(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


@pytest.mark.django_db
def test_should_show_only_own_notifications_with_the_unread_count():
    ana, bea = UsuarioFactory(), UsuarioFactory()
    notificar([ana, ana.pk], "Para Ana", "/mi-formacion/1", "texto")
    notificar([bea], "Para Bea", "/mi-formacion/1")

    datos = _cliente(ana).get(URL).json()

    assert datos["sin_leer"] == 1
    assert [n["titulo"] for n in datos["resultados"]] == ["Para Ana"]


@pytest.mark.django_db
def test_should_require_login():
    assert APIClient().get(URL).status_code == 403
    assert APIClient().post(f"{URL}leer/", {"hasta": 1}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_mark_as_read_only_own_ones_up_to_the_last_one_seen():
    ana, bea = UsuarioFactory(), UsuarioFactory()
    notificar([ana], "Vieja", "/a")
    notificar([bea], "De Bea", "/a")
    vista = Notificacion.objects.get(titulo="De Bea").pk
    notificar([ana], "Llegó con la lista abierta", "/a")

    respuesta = _cliente(ana).post(f"{URL}leer/", {"hasta": vista}, format="json")

    assert respuesta.json() == {"leidas": 1}
    assert set(Notificacion.objects.filter(leida_en__isnull=True).values_list("titulo", flat=True)) == {
        "De Bea", "Llegó con la lista abierta",
    }


@pytest.mark.django_db
def test_should_reject_when_the_id_is_invalid():
    cliente = _cliente(UsuarioFactory())
    for hasta in ("x", 0, 2**70):
        assert cliente.post(f"{URL}leer/", {"hasta": hasta}, format="json").status_code == 400


@pytest.mark.parametrize("url", ["https://malo.example", "//malo.example", "mi-formacion/1"])
def test_should_reject_when_the_url_is_not_a_site_path(url):
    with pytest.raises(ValueError):
        notificar([], "x", url)


@pytest.mark.django_db
def test_should_find_the_team_by_direct_group_or_superuser_permission_and_skip_inactive_accounts():
    permiso = Permission.objects.get(codename="puede_gestionar_campus")
    directa, por_grupo, inactiva, _alumna = (UsuarioFactory() for _ in range(4))
    superusuaria = UsuarioFactory(is_superuser=True)
    directa.user_permissions.add(permiso)
    inactiva.user_permissions.add(permiso)
    inactiva.is_active = False
    inactiva.save()
    grupo = Group.objects.create(name="Equipo")
    grupo.permissions.add(permiso)
    por_grupo.groups.add(grupo)

    assert set(equipo_con_permiso("campus.puede_gestionar_campus")) == {directa, por_grupo, superusuaria}


@pytest.mark.django_db
def test_should_delete_old_notifications_only():
    ana = UsuarioFactory()
    notificar([ana], "Vieja", "/a")
    Notificacion.objects.update(created_at=timezone.now() - timedelta(days=181))
    notificar([ana], "Nueva", "/a")
    assert borrar_viejas() == 1
    assert Notificacion.objects.get().titulo == "Nueva"
