import pytest
from django.contrib.auth.models import Permission
from django.core.management import call_command
from rest_framework.test import APIClient

from escuelas.models import Escuela
from escuelas.tests.factories import EscuelaFactory
from usuarios.tests.factories import UsuarioFactory

URL = "/api/v1/escuela/pagina/"


def _cliente(*codenames):
    usuario = UsuarioFactory()
    for codename in codenames:
        usuario.user_permissions.add(Permission.objects.get(codename=codename))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


CONTENIDO = {
    "titulo": "Sapikuna",
    "historia": {"titulo": "Nuestra historia", "parrafos": ["Uno", "", "Dos"]},
    "trayectoria": {"hitos": [{"anio": "2019", "titulo": "Cuore di donna", "texto": "Salerno"}]},
    "galeria": {"fotos": [{"foto": "https://fotos.example.com/tapiz.jpg", "alt": "Tapiz"}]},
}


@pytest.mark.django_db
def test_should_return_403_when_the_user_lacks_the_page_permission():
    EscuelaFactory()
    cliente = _cliente("puede_gestionar_oferta")
    assert cliente.get(URL).status_code == 403
    assert cliente.put(URL, {"contenido": CONTENIDO}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_save_the_school_page_and_fill_the_missing_sections_when_editing():
    escuela = EscuelaFactory()
    cliente = _cliente("puede_editar_pagina")

    respuesta = cliente.put(URL, {"contenido": CONTENIDO}, format="json")

    assert respuesta.status_code == 200
    contenido = respuesta.json()["contenido"]
    assert contenido["historia"]["parrafos"] == ["Uno", "Dos"]
    assert contenido["trayectoria"]["hitos"][0]["anio"] == "2019"
    assert contenido["objetivos"] == {"titulo": "", "items": []}
    assert contenido["lineas"] == {"titulo": "", "intro": "", "items": []}
    escuela.refresh_from_db()
    assert escuela.pagina_institucional["titulo"] == "Sapikuna"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "contenido, campo",
    [
        ({"foto_portada": "http://inseguro.com/a.jpg"}, "foto_portada"),
        ({"galeria": {"fotos": [{"foto": "javascript:alert(1)"}]}}, "galeria"),
        ({"galeria": {"fotos": [{"foto": "https://a.com/x.jpg"}] * 25}}, "galeria"),
        ({"historia": "texto suelto"}, "historia"),
        ({"trayectoria": {"hitos": [{"anio": "x" * 21}]}}, "trayectoria"),
    ],
)
def test_should_reject_the_school_page_when_the_content_is_invalid(contenido, campo):
    escuela = EscuelaFactory()
    cliente = _cliente("puede_editar_pagina")
    respuesta = cliente.put(URL, {"contenido": contenido}, format="json")
    assert respuesta.status_code == 400
    assert campo in respuesta.json()["errors"]
    escuela.refresh_from_db()
    assert escuela.pagina_institucional == {}


@pytest.mark.django_db
def test_should_reject_an_uploaded_photo_when_it_does_not_exist():
    EscuelaFactory()
    cliente = _cliente("puede_editar_pagina")
    falsa = "/api/v1/publico/fotos/00000000-0000-0000-0000-000000000000/"
    respuesta = cliente.put(URL, {"contenido": {"foto_portada": falsa}}, format="json")
    assert respuesta.status_code == 400


@pytest.mark.django_db
def test_should_drop_unknown_keys_when_saving_the_school_page():
    escuela = EscuelaFactory()
    _cliente("puede_editar_pagina").put(URL, {"contenido": {"script": "<script>", "titulo": "X"}}, format="json")
    escuela.refresh_from_db()
    assert "script" not in escuela.pagina_institucional


@pytest.mark.django_db
def test_should_show_the_school_page_publicly_when_the_school_is_active(api_client):
    escuela = EscuelaFactory(pagina_institucional={"titulo": "Sapikuna"})
    datos = api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/institucional/").json()
    assert datos["escuela"]["nombre"] == escuela.nombre
    assert datos["contenido"]["titulo"] == "Sapikuna"
    assert datos["contenido"]["galeria"]["fotos"] == []


@pytest.mark.django_db
def test_should_return_404_for_the_public_school_page_when_the_school_is_inactive(api_client):
    escuela = EscuelaFactory(activa=False)
    assert api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/institucional/").status_code == 404


@pytest.mark.django_db
def test_should_return_an_empty_page_when_the_stored_content_is_invalid(api_client):
    escuela = EscuelaFactory(pagina_institucional={"historia": "roto"})
    datos = api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/institucional/").json()
    assert datos["contenido"]["historia"] == {"titulo": "", "parrafos": []}


@pytest.mark.django_db
def test_should_flag_the_stored_content_in_the_editor_when_it_is_invalid():
    EscuelaFactory(pagina_institucional={"historia": "roto"})
    datos = _cliente("puede_editar_pagina").get(URL).json()
    assert datos["contenido_invalido"] is True


@pytest.mark.django_db
def test_should_drop_gallery_rows_without_photo_when_saving():
    EscuelaFactory()
    contenido = {"galeria": {"fotos": [{"foto": "", "alt": "sin foto"}, {"foto": "https://a.com/x.jpg", "alt": "Tapiz"}]}}
    datos = _cliente("puede_editar_pagina").put(URL, {"contenido": contenido}, format="json").json()["contenido"]
    assert datos["galeria"]["fotos"] == [{"foto": "https://a.com/x.jpg", "alt": "Tapiz"}]


@pytest.mark.django_db
def test_should_seed_the_school_page_only_when_it_is_empty(api_client):
    call_command("seed_sapikuna")
    datos = api_client.get("/api/v1/publico/escuelas/sapikuna/institucional/").json()["contenido"]
    assert len(datos["lineas"]["items"]) == 3
    assert len(datos["trayectoria"]["hitos"]) > 5

    Escuela.objects.filter(slug="sapikuna").update(pagina_institucional={"titulo": "Editada"})
    call_command("seed_sapikuna")
    assert Escuela.objects.get(slug="sapikuna").pagina_institucional == {"titulo": "Editada"}


@pytest.mark.django_db
def test_should_store_gallery_videos_as_a_canonical_youtube_link_and_drop_empty_rows():
    EscuelaFactory()
    videos = [{"link": "https://www.youtube.com/watch?v=LXIXKJcUxtk&t=5s", "titulo": "Canción"}, {"link": " ", "titulo": "vacío"}]
    datos = _cliente("puede_editar_pagina").put(URL, {"contenido": {"galeria": {"videos": videos}}}, format="json").json()
    assert datos["contenido"]["galeria"]["videos"] == [{"link": "https://youtu.be/LXIXKJcUxtk", "titulo": "Canción"}]


@pytest.mark.django_db
@pytest.mark.parametrize(
    "videos",
    [[{"link": "https://vimeo.com/123456"}], [{"link": "https://evil.com/watch?v=LXIXKJcUxtk"}], [{"link": "https://youtu.be/LXIXKJcUxtk"}] * 13],
)
def test_should_reject_gallery_videos_when_they_are_not_from_youtube_or_too_many(videos):
    EscuelaFactory()
    respuesta = _cliente("puede_editar_pagina").put(URL, {"contenido": {"galeria": {"videos": videos}}}, format="json")
    assert respuesta.status_code == 400 and "galeria" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_read_a_page_saved_before_videos_existed(api_client):
    escuela = EscuelaFactory(pagina_institucional={"galeria": {"titulo": "", "fotos": []}})
    datos = api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/institucional/").json()["contenido"]
    assert datos["galeria"]["videos"] == []
