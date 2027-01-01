import io
import os
from datetime import timedelta

import pytest
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from archivos import services
from archivos.models import Archivo
from campus.models import Material, Modulo
from cursos.models import PaginaCurso
from escuelas.tests.factories import CursoFactory, EdicionFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from usuarios.tests.factories import UsuarioFactory


def _cliente(*codenames):
    usuario = UsuarioFactory()
    for codename in codenames:
        usuario.user_permissions.add(Permission.objects.get(codename=codename))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def _imagen(formato="JPEG", tamanio=(800, 600), modo="RGB", con_exif=False):
    salida = io.BytesIO()
    imagen = Image.new(modo, tamanio, (200, 100, 50, 128) if modo == "RGBA" else (200, 100, 50))
    extra = {}
    if con_exif:
        exif = Image.Exif()
        exif[0x010F] = "MarcaDeCelular"  # Make
        exif[0x0131] = "AppDeFotos"  # Software
        extra["exif"] = exif
    imagen.save(salida, format=formato, **extra)
    return salida.getvalue()


def _subir(cliente, ruta, datos, nombre, content_type="application/octet-stream"):
    return cliente.post(ruta, {"archivo": SimpleUploadedFile(nombre, datos, content_type=content_type)}, format="multipart")


FOTOS = "/api/v1/escuela/archivos/fotos/"
MATERIAL = "/api/v1/escuela/archivos/material/"


# ── Fotos ──────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_reencode_a_photo_without_metadata_and_serve_it_publicly(api_client):
    respuesta = _subir(_cliente("puede_editar_pagina"), FOTOS, _imagen(con_exif=True), "../../Taller Sapikuna.jpg")

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["url"] == f"/api/v1/publico/fotos/{datos['id']}/"
    assert datos["nombre"] == "Taller Sapikuna.jpg"
    archivo = Archivo.objects.get(pk=datos["id"])
    assert archivo.archivo.name.startswith("foto/") and str(archivo.id) in archivo.archivo.name
    with archivo.archivo.open("rb") as f:
        guardada = Image.open(io.BytesIO(f.read()))
    assert guardada.format == "JPEG"
    assert not guardada.getexif()

    publica = api_client.get(datos["url"])
    assert publica.status_code == 200
    assert publica["Content-Type"] == "image/jpeg"
    assert "immutable" in publica["Cache-Control"]
    assert publica["Content-Security-Policy"].startswith("sandbox")
    assert publica["X-Content-Type-Options"] == "nosniff"


@pytest.mark.django_db
def test_should_shrink_big_photos_and_keep_transparency_as_png():
    grande = _subir(_cliente("puede_editar_pagina"), FOTOS, _imagen(tamanio=(5000, 3000)), "grande.jpg").json()
    with Archivo.objects.get(pk=grande["id"]).archivo.open("rb") as f:
        assert max(Image.open(f).size) == 2400

    png = _subir(_cliente("puede_editar_pagina"), FOTOS, _imagen("PNG", modo="RGBA"), "logo.png").json()
    assert png["content_type"] == "image/png"


@pytest.mark.django_db
@pytest.mark.parametrize("datos, nombre", [(b"<script>alert(1)</script>", "foto.jpg"), (b"%PDF-1.7 ...", "foto.png"), (b"GIF89a....", "a.gif")])
def test_should_reject_anything_that_is_not_a_real_photo(datos, nombre):
    respuesta = _subir(_cliente("puede_editar_pagina"), FOTOS, datos, nombre, "image/jpeg")
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "imagen_invalida"
    assert not Archivo.objects.exists()


@pytest.mark.django_db
def test_should_reject_photos_over_the_size_limit(monkeypatch):
    monkeypatch.setitem(services.TAMANIO_MAXIMO, Archivo.Tipo.FOTO, 1000)
    respuesta = _subir(_cliente("puede_editar_pagina"), FOTOS, _imagen(), "foto.jpg")
    assert respuesta.status_code == 400 and respuesta.json()["code"] == "archivo_muy_grande"


@pytest.mark.django_db
def test_should_require_the_matching_permission_to_upload(api_client):
    assert _subir(_cliente("puede_gestionar_campus"), FOTOS, _imagen(), "a.jpg").status_code == 403
    assert _subir(_cliente("puede_editar_pagina"), MATERIAL, b"%PDF-1.4", "a.pdf").status_code == 403
    assert _subir(api_client, FOTOS, _imagen(), "a.jpg").status_code in (401, 403)


@pytest.mark.django_db
def test_should_not_serve_material_through_the_public_photo_url(api_client):
    archivo_id = _subir(_cliente("puede_gestionar_campus"), MATERIAL, b"%PDF-1.4 hola", "apunte.pdf").json()["id"]
    assert api_client.get(f"/api/v1/publico/fotos/{archivo_id}/").status_code == 404


# ── Material ───────────────────────────────────────────────────────────────────


def _material_con_archivo(edicion, disponible_desde=None):
    cliente = _cliente("puede_gestionar_campus")
    archivo_id = _subir(cliente, MATERIAL, b"%PDF-1.4 apunte de urdido", "Urdido.pdf").json()["id"]
    modulo = Modulo.objects.create(edicion=edicion, titulo="Cátedra A", disponible_desde=disponible_desde)
    respuesta = cliente.post(
        "/api/v1/escuela/campus/materiales/", {"modulo": modulo.pk, "titulo": "Apunte", "archivo": archivo_id}, format="json"
    )
    assert respuesta.status_code == 201, respuesta.json()
    return Material.objects.get(pk=respuesta.json()["id"]), cliente


@pytest.mark.django_db
def test_should_let_only_confirmed_students_download_uploaded_material():
    plan = PlanPagoFactory()
    material, staff = _material_con_archivo(plan.edicion)
    confirmada = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    en_espera = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA)
    ruta = f"/api/v1/campus/materiales/{material.pk}/archivo/"

    respuesta = _cliente_de(confirmada.alumna).get(ruta)
    assert respuesta.status_code == 200
    assert respuesta["Content-Type"] == "application/pdf"
    assert respuesta["Cache-Control"] == "private, no-store"
    assert b"".join(respuesta.streaming_content).startswith(b"%PDF-")

    assert _cliente_de(en_espera.alumna).get(ruta).status_code == 404
    assert _cliente_de(UsuarioFactory()).get(ruta).status_code == 404
    assert staff.get(f"/api/v1/escuela/campus/materiales/{material.pk}/archivo/").status_code == 200

    formacion = _cliente_de(confirmada.alumna).get(f"/api/v1/campus/ediciones/{plan.edicion_id}/").json()
    item = formacion["modulos"][0]["materiales"][0]
    assert item["url"] == ruta and item["es_archivo"] is True


def _cliente_de(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


@pytest.mark.django_db
def test_should_hide_uploaded_material_until_its_module_opens():
    plan = PlanPagoFactory()
    material, _ = _material_con_archivo(plan.edicion, disponible_desde=timezone.localdate() + timedelta(days=5))
    confirmada = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    assert _cliente_de(confirmada.alumna).get(f"/api/v1/campus/materiales/{material.pk}/archivo/").status_code == 404


@pytest.mark.django_db
def test_should_reject_a_disguised_file_as_material():
    respuesta = _subir(_cliente("puede_gestionar_campus"), MATERIAL, b"MZ\x90\x00 ejecutable", "apunte.pdf", "application/pdf")
    assert respuesta.status_code == 400 and respuesta.json()["code"] == "formato_no_permitido"


@pytest.mark.django_db
def test_should_require_exactly_one_of_link_or_file():
    cliente = _cliente("puede_gestionar_campus")
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="M")
    archivo_id = _subir(cliente, MATERIAL, b"%PDF-1.4", "a.pdf").json()["id"]
    ruta = "/api/v1/escuela/campus/materiales/"
    ambos = cliente.post(ruta, {"modulo": modulo.pk, "titulo": "x", "url": "https://drive.google.com/x", "archivo": archivo_id}, format="json")
    ninguno = cliente.post(ruta, {"modulo": modulo.pk, "titulo": "x"}, format="json")
    assert ambos.status_code == 400 and ninguno.status_code == 400


@pytest.mark.django_db
def test_should_not_reuse_a_file_in_two_materials():
    material, cliente = _material_con_archivo(EdicionFactory())
    otro = cliente.post(
        "/api/v1/escuela/campus/materiales/",
        {"modulo": material.modulo_id, "titulo": "Copia", "archivo": str(material.archivo_id)},
        format="json",
    )
    assert otro.status_code == 400 and "archivo" in otro.json()["errors"]


# ── Página principal ──────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_accept_an_uploaded_photo_in_the_home_page():
    curso = CursoFactory()
    cliente = _cliente("puede_editar_pagina")
    url = _subir(cliente, FOTOS, _imagen(), "portada.jpg").json()["url"]
    respuesta = cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": {"foto_portada": url}}, format="json")
    assert respuesta.status_code == 200 and respuesta.json()["contenido"]["foto_portada"] == url

    falsa = "/api/v1/publico/fotos/00000000-0000-0000-0000-000000000000/"
    respuesta = cliente.put(f"/api/v1/escuela/cursos/{curso.pk}/pagina/", {"contenido": {"foto_portada": falsa}}, format="json")
    assert respuesta.status_code == 400


# ── Limpieza ──────────────────────────────────────────────────────────────────


@pytest.mark.django_db(transaction=True)
def test_should_delete_unused_files_after_a_day_and_keep_the_used_ones():
    curso = CursoFactory()
    fotos = _cliente("puede_editar_pagina")
    usada = Archivo.objects.get(pk=_subir(fotos, FOTOS, _imagen(), "usada.jpg").json()["id"])
    sin_usar = Archivo.objects.get(pk=_subir(fotos, FOTOS, _imagen(), "sin-usar.jpg").json()["id"])
    PaginaCurso.objects.create(curso=curso, contenido={"foto_portada": usada.url_publica})
    material, cliente = _material_con_archivo(EdicionFactory())
    huerfano = Archivo.objects.get(pk=_subir(cliente, MATERIAL, b"%PDF-1.4", "viejo.pdf").json()["id"])
    reciente = Archivo.objects.get(pk=_subir(cliente, MATERIAL, b"%PDF-1.4", "recien.pdf").json()["id"])
    hace_dos_dias = timezone.now() - timedelta(days=2)
    Archivo.objects.exclude(pk=reciente.pk).update(created_at=hace_dos_dias)
    ruta_sin_usar = sin_usar.archivo.path

    assert services.limpiar_huerfanos() == 2

    assert set(Archivo.objects.values_list("pk", flat=True)) == {usada.pk, material.archivo_id, reciente.pk}
    assert not Archivo.objects.filter(pk=huerfano.pk).exists()
    assert not os.path.exists(ruta_sin_usar)


@pytest.mark.django_db(transaction=True)
def test_should_keep_a_photo_when_it_is_used_only_in_the_school_page():
    escuela = CursoFactory().escuela
    fotos = _cliente("puede_editar_pagina")
    usada = Archivo.objects.get(pk=_subir(fotos, FOTOS, _imagen(), "galeria.jpg").json()["id"])
    escuela.pagina_institucional = {"galeria": {"fotos": [{"foto": usada.url_publica, "alt": "Tapiz"}]}}
    escuela.save()
    Archivo.objects.update(created_at=timezone.now() - timedelta(days=2))

    assert services.limpiar_huerfanos() == 0
    assert Archivo.objects.filter(pk=usada.pk).exists()


@pytest.mark.django_db
def test_should_accept_a_48_megapixel_phone_photo_but_not_a_png_that_size():
    cliente = _cliente("puede_editar_pagina")
    assert _subir(cliente, FOTOS, _imagen(tamanio=(8064, 6048)), "celular.jpg").status_code == 201
    respuesta = _subir(cliente, FOTOS, _imagen("PNG", tamanio=(8064, 6048)), "celular.png")
    assert respuesta.json()["code"] == "imagen_muy_grande"
