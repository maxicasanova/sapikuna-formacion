import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command

from cursos.models import Edicion, PlanPago
from escuelas.management.commands.seed_sapikuna import GRUPO_ADMINISTRACION
from escuelas.models import Escuela
from usuarios.tests.factories import UsuarioFactory


@pytest.mark.django_db
def test_should_create_school_edition_and_example_plans_when_seeding():
    call_command("seed_sapikuna")
    edicion = Edicion.objects.get(slug="diplomatura-2027")
    assert edicion.curso.escuela.slug == "sapikuna"
    assert edicion.inscripcion_abierta is False
    assert edicion.planes.count() == 3
    for plan in edicion.planes.all():
        plan.full_clean()


@pytest.mark.django_db
def test_should_not_duplicate_anything_when_seeding_twice():
    call_command("seed_sapikuna")
    call_command("seed_sapikuna")
    assert Escuela.objects.count() == 1
    assert Edicion.objects.count() == 1
    assert PlanPago.objects.count() == 3


@pytest.mark.django_db
def test_should_give_admin_group_the_enrollment_permissions_when_seeding(api_client):
    call_command("seed_sapikuna")
    usuaria = UsuarioFactory()
    usuaria.groups.add(Group.objects.get(name=GRUPO_ADMINISTRACION))
    api_client.force_authenticate(user=usuaria)
    permisos = api_client.get("/api/v1/auth/me/").json()["permisos"]
    assert permisos == {
        "puede_ver_inscripciones": True,
        "puede_exportar_inscripciones": True,
        "puede_gestionar_inscripciones": True,
        "puede_gestionar_oferta": True,
        "puede_gestionar_campus": True,
        "puede_editar_pagina": True,
        "puede_gestionar_talleres": True,
    }


@pytest.mark.django_db
def test_should_expose_permissions_as_false_when_user_has_none(alumna_client):
    permisos = alumna_client.get("/api/v1/auth/me/").json()["permisos"]
    assert set(permisos.values()) == {False}
