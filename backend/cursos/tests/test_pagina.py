import pytest
from django.contrib.auth.models import Permission
from django.core.management import call_command
from rest_framework.test import APIClient

from cursos.models import PaginaCurso
from escuelas.models import Escuela
from escuelas.tests.factories import CursoFactory, EdicionFactory
from usuarios.tests.factories import UsuarioFactory


def _cliente(*codenames):
    usuario = UsuarioFactory()
    for codename in codenames:
        usuario.user_permissions.add(Permission.objects.get(codename=codename))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente, usuario


CONTENIDO = {
    "etiqueta": "DIPLOMATURA",
    "chips": ["Híbrida"],
    "foto_portada": "https://fotos.example.com/tapiz.jpg",
    "credenciales": [{"titulo": "Desde 2010", "texto": "Taller"}],
    "programa": {"titulo": "Qué vas a aprender", "bloques": [{"etiqueta": "CÁTEDRA A", "titulo": "Taller", "temas": ["Urdido"]}]},
}


@pytest.mark.django_db
def test_should_return_403_without_the_page_permission():
    curso = CursoFactory()
    cliente, _ = _cliente("puede_gestionar_oferta")
    assert cliente.get(f"/api/v1/escuela/cursos/{curso.pk}/pagina/").status_code == 403
    assert cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": CONTENIDO}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_save_the_page_and_fill_the_missing_sections():
    curso = CursoFactory()
    cliente, usuario = _cliente("puede_editar_pagina")

    respuesta = cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": CONTENIDO}, format="json")

    assert respuesta.status_code == 200
    contenido = respuesta.json()["contenido"]
    assert contenido["programa"]["bloques"][0]["temas"] == ["Urdido"]
    assert contenido["direccion"] == {
        "etiqueta": "", "nombre": "", "parrafos": [], "cita": "", "distinciones": [], "foto": "", "foto_alt": "",
    }
    assert contenido["cierre"] == {"titulo": "", "texto": ""}
    pagina = PaginaCurso.objects.get(curso=curso)
    assert pagina.actualizado_por == usuario


@pytest.mark.django_db
def test_should_return_an_empty_page_when_nothing_was_saved():
    curso = CursoFactory()
    cliente, _ = _cliente("puede_editar_pagina")
    contenido = cliente.get(f"/api/v1/escuela/cursos/{curso.pk}/pagina/").json()["contenido"]
    assert contenido["credenciales"] == [] and contenido["modalidad"]["items"] == []


@pytest.mark.django_db
@pytest.mark.parametrize(
    "contenido, campo",
    [
        ({"foto_portada": "http://inseguro.com/a.jpg"}, "foto_portada"),
        ({"direccion": {"foto": "javascript:alert(1)"}}, "direccion"),
        ({"chips": ["x"] * 7}, "chips"),
        ({"etiqueta": "x" * 61}, "etiqueta"),
        ({"programa": "texto suelto"}, "programa"),
    ],
)
def test_should_reject_invalid_content(contenido, campo):
    curso = CursoFactory()
    cliente, _ = _cliente("puede_editar_pagina")
    respuesta = cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": contenido}, format="json")
    assert respuesta.status_code == 400
    assert campo in respuesta.json()["errors"]
    assert not PaginaCurso.objects.filter(curso=curso).exists()


@pytest.mark.django_db
def test_should_drop_unknown_keys():
    curso = CursoFactory()
    cliente, _ = _cliente("puede_editar_pagina")
    cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": {"script": "<script>", "etiqueta": "X"}}, format="json")
    assert "script" not in PaginaCurso.objects.get(curso=curso).contenido


@pytest.mark.django_db
def test_should_feature_a_cohort_and_show_it_with_its_page_on_the_home(api_client):
    edicion = EdicionFactory()
    PaginaCurso.objects.create(curso=edicion.curso, contenido={"etiqueta": "DIPLOMATURA"})
    cliente, _ = _cliente("puede_gestionar_oferta")

    respuesta = cliente.post(f"/api/v1/escuela/ediciones/{edicion.pk}/destacar/")

    assert respuesta.status_code == 200 and respuesta.json()["destacada"] is True
    portada = api_client.get(f"/api/v1/publico/escuelas/{edicion.curso.escuela.slug}/portada/").json()
    assert portada["edicion_destacada"] == edicion.slug
    assert portada["pagina"]["etiqueta"] == "DIPLOMATURA"


@pytest.mark.django_db
def test_should_not_feature_a_cohort_of_an_unpublished_course():
    edicion = EdicionFactory(curso=CursoFactory(publicado=False))
    cliente, _ = _cliente("puede_gestionar_oferta")
    respuesta = cliente.post(f"/api/v1/escuela/ediciones/{edicion.pk}/destacar/")
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "curso_no_publicado"


@pytest.mark.django_db
def test_should_require_the_offer_permission_to_feature_a_cohort():
    edicion = EdicionFactory()
    cliente, _ = _cliente("puede_editar_pagina")
    assert cliente.post(f"/api/v1/escuela/ediciones/{edicion.pk}/destacar/").status_code == 403


@pytest.mark.django_db
def test_should_hide_the_featured_cohort_if_its_course_gets_unpublished(api_client):
    edicion = EdicionFactory()
    escuela = edicion.curso.escuela
    Escuela.objects.filter(pk=escuela.pk).update(edicion_destacada=edicion)
    edicion.curso.publicado = False
    edicion.curso.save()
    portada = api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/portada/").json()
    assert portada["edicion_destacada"] is None and portada["pagina"]["credenciales"] == []


@pytest.mark.django_db
def test_should_return_404_for_an_inactive_school(api_client):
    escuela = CursoFactory().escuela
    escuela.activa = False
    escuela.save()
    assert api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/portada/").status_code == 404


@pytest.mark.django_db
def test_should_seed_the_diploma_page_and_feature_its_cohort(api_client):
    call_command("seed_sapikuna")
    portada = api_client.get("/api/v1/publico/escuelas/sapikuna/portada/").json()
    assert portada["edicion_destacada"] == "diplomatura-2027"
    assert len(portada["pagina"]["programa"]["bloques"]) == 3
    assert portada["pagina"]["direccion"]["nombre"] == "Prof. Marisa Taborelli"


@pytest.mark.django_db
def test_should_list_courses_for_the_page_editor_only_with_permission():
    edicion = EdicionFactory()
    Escuela.objects.filter(pk=edicion.curso.escuela_id).update(edicion_destacada=edicion)
    sin, _ = _cliente("puede_gestionar_oferta")
    assert sin.get("/api/v1/escuela/paginas/").status_code == 403
    con, _ = _cliente("puede_editar_pagina")
    assert con.get("/api/v1/escuela/paginas/").json() == [
        {"id": edicion.curso.id, "nombre": edicion.curso.nombre, "publicado": True, "destacado": True}
    ]


@pytest.mark.django_db
def test_should_drop_blank_lines_from_lists():
    curso = CursoFactory()
    cliente, _ = _cliente("puede_editar_pagina")
    contenido = {"programa": {"bloques": [{"titulo": "A", "temas": ["Urdido", "", "  "]}]}, "direccion": {"parrafos": ["Uno", ""]}}
    datos = cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": contenido}, format="json").json()["contenido"]
    assert datos["programa"]["bloques"][0]["temas"] == ["Urdido"]
    assert datos["direccion"]["parrafos"] == ["Uno"]


@pytest.mark.django_db
def test_should_return_400_when_the_body_is_not_an_object():
    curso = CursoFactory()
    cliente, _ = _cliente("puede_editar_pagina")
    assert cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", [1, 2], format="json").status_code == 400


@pytest.mark.django_db
def test_should_list_every_cohort_for_the_enrollments_panel():
    publicada = EdicionFactory()
    oculta = EdicionFactory(curso=CursoFactory(publicado=False))
    Escuela.objects.filter(pk=publicada.curso.escuela_id).update(edicion_destacada=publicada)
    sin, _ = _cliente("puede_gestionar_oferta")
    assert sin.get("/api/v1/escuela/inscripciones/ediciones/").status_code == 403
    con, _ = _cliente("puede_ver_inscripciones")
    datos = {e["id"]: e for e in con.get("/api/v1/escuela/inscripciones/ediciones/").json()}
    assert datos[publicada.pk]["destacada"] is True
    assert datos[oculta.pk]["destacada"] is False
