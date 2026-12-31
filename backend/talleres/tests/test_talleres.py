from datetime import timedelta

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.utils import timezone
from rest_framework.test import APIClient

from archivos.models import Archivo
from archivos.services import limpiar_huerfanos
from talleres.models import Acceso, MaterialTaller, Solicitud
from core.youtube import id_de_youtube
from talleres.services import dar_acceso
from usuarios.models import Usuario
from usuarios.email_confirmado import confirmar
from usuarios.tests.factories import UsuarioFactory

from .factories import LeccionFactory, PackFactory, TallerFactory

VER = "puede_ver_inscripciones"
GESTIONAR = "puede_gestionar_inscripciones"
EXPORTAR = "puede_exportar_inscripciones"
TALLERES = "puede_gestionar_talleres"


@pytest.fixture(autouse=True)
def _limpiar_limites():
    # El límite por IP vive en el cache: cada test arranca de cero.
    cache.clear()
    yield
    cache.clear()


def _staff(*codenames):
    usuario = UsuarioFactory()
    usuario.user_permissions.add(*Permission.objects.filter(codename__in=codenames))
    return usuario


def _cliente(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def _solicitar(api_client, escuela, **datos):
    cuerpo = {"nombre": "Ana Pérez", "email": "ana@example.com", "pais": "Uruguay", "acepta": True, **datos}
    return api_client.post(f"/api/v1/publico/escuelas/{escuela.slug}/solicitudes-talleres/", cuerpo, format="json")


# ── Links de YouTube ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "valor",
    [
        "https://youtu.be/LXIXKJcUxtk",
        "https://www.youtube.com/watch?v=LXIXKJcUxtk&list=PLx&index=1",
        "https://m.youtube.com/watch?v=LXIXKJcUxtk",
        "https://www.youtube.com/embed/LXIXKJcUxtk",
        "https://www.youtube-nocookie.com/embed/LXIXKJcUxtk",
        "LXIXKJcUxtk",
    ],
)
def test_should_extract_the_video_id_when_the_link_is_from_youtube(valor):
    assert id_de_youtube(valor) == "LXIXKJcUxtk"


@pytest.mark.parametrize(
    "valor",
    ["https://vimeo.com/123", "https://evil.com/watch?v=LXIXKJcUxtk", "javascript:alert(1)", "https://youtu.be/", "corto"],
)
def test_should_reject_the_link_when_it_is_not_a_youtube_video(valor):
    assert id_de_youtube(valor) is None


# ── Público ───────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_list_only_published_workshops_without_class_videos_when_browsing_the_catalog(api_client):
    taller = TallerFactory(video_presentacion="AAAAAAAAAAA")
    LeccionFactory(taller=taller, video="BBBBBBBBBBB", duracion_minutos=10)
    LeccionFactory(taller=taller, video="CCCCCCCCCCC", duracion_minutos=20)
    TallerFactory(publicado=False, nombre="Oculto")

    datos = api_client.get("/api/v1/publico/talleres/").json()
    detalle = api_client.get(f"/api/v1/publico/talleres/{taller.slug}/")

    assert [t["nombre"] for t in datos["talleres"]] == [taller.nombre]
    assert datos["talleres"][0]["cantidad_clases"] == 2
    assert datos["talleres"][0]["duracion_total_minutos"] == 30
    assert detalle.status_code == 200
    assert "BBBBBBBBBBB" not in detalle.content.decode() and "CCCCCCCCCCC" not in detalle.content.decode()
    assert detalle.json()["video_presentacion"] == "AAAAAAAAAAA"


@pytest.mark.django_db
def test_should_return_404_when_the_workshop_is_not_published(api_client):
    taller = TallerFactory(publicado=False)
    assert api_client.get(f"/api/v1/publico/talleres/{taller.slug}/").status_code == 404


@pytest.mark.django_db
def test_should_compute_the_separate_price_in_the_backend_when_showing_a_pack(api_client):
    a = TallerFactory(precio="20000.00")
    b = TallerFactory(escuela=a.escuela, precio="15000.00")
    pack = PackFactory(escuela=a.escuela, precio="30000.00")
    pack.talleres.set([a, b])

    datos = api_client.get(f"/api/v1/publico/packs/{pack.slug}/").json()

    assert datos["precio_por_separado"] == "35000.00"
    assert datos["precio"] == "30000.00"


@pytest.mark.django_db
def test_should_hide_a_pack_when_less_than_two_of_its_workshops_are_published(api_client):
    a = TallerFactory()
    b = TallerFactory(escuela=a.escuela, publicado=False)
    pack = PackFactory(escuela=a.escuela)
    pack.talleres.set([a, b])

    assert api_client.get(f"/api/v1/publico/packs/{pack.slug}/").status_code == 404
    assert api_client.get("/api/v1/publico/talleres/").json()["packs"] == []


# ── Pedidos ───────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_save_the_request_and_email_school_and_person_when_someone_asks_for_a_workshop(
    api_client, django_capture_on_commit_callbacks
):
    taller = TallerFactory()

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = _solicitar(api_client, taller.escuela, taller=taller.slug, ciudad="Montevideo", mensaje="¡Hola!")

    assert respuesta.status_code == 201
    solicitud = Solicitud.objects.get()
    assert solicitud.taller == taller and solicitud.pais == "Uruguay"
    a_la_escuela = next(m for m in mail.outbox if m.to == [taller.escuela.email_contacto])
    assert a_la_escuela.reply_to == ["ana@example.com"]
    assert "Montevideo" in a_la_escuela.body and "¡Hola!" in a_la_escuela.body
    assert any(m.to == ["ana@example.com"] for m in mail.outbox)


@pytest.mark.django_db
def test_should_reject_the_request_when_the_workshop_is_missing_or_unpublished(api_client):
    taller = TallerFactory(publicado=False)
    assert _solicitar(api_client, taller.escuela).status_code == 400
    assert _solicitar(api_client, taller.escuela, taller=taller.slug).status_code == 400
    assert _solicitar(api_client, taller.escuela, taller=taller.slug, acepta=False).status_code == 400
    assert not Solicitud.objects.exists()


@pytest.mark.django_db
def test_should_answer_ok_but_save_nothing_when_a_bot_fills_the_trap_field(api_client):
    taller = TallerFactory()
    respuesta = _solicitar(api_client, taller.escuela, taller=taller.slug, sitio_web="http://spam")
    assert respuesta.status_code == 201
    assert not Solicitud.objects.exists()


# ── Acceso a mano ─────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_create_the_account_and_send_a_password_link_when_giving_access_to_a_new_email(
    django_capture_on_commit_callbacks,
):
    taller = TallerFactory()
    escuela_staff = _staff(VER, GESTIONAR)

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = _cliente(escuela_staff).post(
            "/api/v1/escuela/talleres-accesos/",
            {"email": "Nueva@Example.com ", "nombre": "Nueva", "talleres": [taller.pk], "nota": "Pagó por transferencia"},
            format="json",
        )

    assert respuesta.status_code == 201
    assert respuesta.json()["cuenta_nueva"] is True
    usuario = Usuario.objects.get(email="nueva@example.com")
    assert not usuario.has_usable_password()
    acceso = Acceso.objects.get(alumna=usuario)
    assert acceso.otorgado_por == escuela_staff and acceso.nota == "Pagó por transferencia"
    assert len(mail.outbox) == 1
    assert "/restablecer-contrasena#uid=" in mail.outbox[0].body
    assert taller.nombre in mail.outbox[0].body


@pytest.mark.django_db
def test_should_not_duplicate_access_nor_email_when_giving_the_same_workshop_twice(django_capture_on_commit_callbacks):
    taller = TallerFactory()
    alumna = UsuarioFactory()
    confirmar(alumna)

    with django_capture_on_commit_callbacks(execute=True):
        dar_acceso(email=alumna.email, talleres=[taller], otorgado_por=None)
        _, nuevos, cuenta_nueva = dar_acceso(email=alumna.email, talleres=[taller], otorgado_por=None)

    assert nuevos == [] and cuenta_nueva is False
    assert Acceso.objects.filter(alumna=alumna).count() == 1
    assert len(mail.outbox) == 1
    assert "restablecer-contrasena" not in mail.outbox[0].body  # ya tenía contraseña


@pytest.mark.django_db
def test_should_keep_the_password_when_giving_access_to_a_panel_account():
    superusuaria = UsuarioFactory(is_superuser=True)
    staff = _staff(GESTIONAR)
    for cuenta in (superusuaria, staff):
        cuenta.set_password("clave-Larga-4821")
        cuenta.save()
        dar_acceso(email=cuenta.email, talleres=[TallerFactory()], otorgado_por=superusuaria)
        cuenta.refresh_from_db()
        assert cuenta.has_usable_password()


@pytest.mark.django_db
def test_should_drop_the_old_password_when_giving_access_to_an_unconfirmed_email(django_capture_on_commit_callbacks):
    impostora = UsuarioFactory()  # se registró con un email que nadie confirmó
    impostora.set_password("clave-Larga-4821")
    impostora.save()

    with django_capture_on_commit_callbacks(execute=True):
        dar_acceso(email=impostora.email, talleres=[TallerFactory()], otorgado_por=None)

    impostora.refresh_from_db()
    assert not impostora.has_usable_password()
    assert "Ya había una cuenta" in mail.outbox[0].body
    assert "/restablecer-contrasena#uid=" in mail.outbox[0].body


@pytest.mark.django_db
def test_should_mark_the_request_as_handled_when_giving_access_from_it():
    taller = TallerFactory()
    solicitud = Solicitud.objects.create(escuela=taller.escuela, taller=taller, nombre="Ana", email="ana@x.com", pais="Chile")
    staff = _staff(VER, GESTIONAR)

    _cliente(staff).post(
        "/api/v1/escuela/talleres-accesos/",
        {"email": "ana@x.com", "talleres": [taller.pk], "solicitud": solicitud.pk},
        format="json",
    )

    solicitud.refresh_from_db()
    assert solicitud.atendida_en is not None and solicitud.atendida_por == staff


@pytest.mark.django_db
def test_should_send_a_new_password_link_when_an_account_created_by_the_school_forgot_it(api_client):
    taller = TallerFactory()
    dar_acceso(email="sin-clave@example.com", talleres=[taller], otorgado_por=None)
    mail.outbox.clear()

    api_client.post("/api/v1/auth/contrasena/olvide/", {"email": "sin-clave@example.com"}, format="json")

    assert len(mail.outbox) == 1 and "restablecer-contrasena" in mail.outbox[0].body


# ── Lo que ve la alumna ───────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_show_videos_and_material_only_when_the_student_has_current_access():
    taller = TallerFactory()
    leccion = LeccionFactory(taller=taller, video="BBBBBBBBBBB")
    archivo = Archivo.objects.create(
        tipo=Archivo.Tipo.MATERIAL, archivo=ContentFile(b"%PDF-1.4 prueba", name="x.pdf"),
        nombre="ejemplos.pdf", content_type="application/pdf", tamanio_bytes=15,
    )
    material = MaterialTaller.objects.create(taller=taller, leccion=leccion, titulo="Ejemplos", archivo=archivo)
    alumna, otra = UsuarioFactory(), UsuarioFactory()
    acceso = Acceso.objects.create(alumna=alumna, taller=taller)

    con_acceso, sin_acceso = _cliente(alumna), _cliente(otra)
    detalle = con_acceso.get(f"/api/v1/talleres/mios/{taller.slug}/")
    assert detalle.status_code == 200
    assert detalle.json()["lecciones"][0]["video"] == "BBBBBBBBBBB"
    assert detalle.json()["lecciones"][0]["materiales"][0]["titulo"] == "Ejemplos"
    assert con_acceso.get(f"/api/v1/talleres/materiales/{material.pk}/archivo/").status_code == 200
    assert [t["slug"] for t in con_acceso.get("/api/v1/talleres/mios/").json()] == [taller.slug]

    assert sin_acceso.get(f"/api/v1/talleres/mios/{taller.slug}/").status_code == 404
    assert sin_acceso.get(f"/api/v1/talleres/materiales/{material.pk}/archivo/").status_code == 404
    assert sin_acceso.get("/api/v1/talleres/mios/").json() == []

    acceso.revocado_en = timezone.now()
    acceso.save()
    assert con_acceso.get(f"/api/v1/talleres/mios/{taller.slug}/").status_code == 404
    assert con_acceso.get(f"/api/v1/talleres/materiales/{material.pk}/archivo/").status_code == 404


@pytest.mark.django_db
def test_should_return_403_when_not_logged_in_asking_for_my_workshops(api_client):
    assert api_client.get("/api/v1/talleres/mios/").status_code == 403


@pytest.mark.django_db
def test_should_cut_access_and_keep_the_record_when_the_school_removes_it():
    taller = TallerFactory()
    acceso = Acceso.objects.create(alumna=UsuarioFactory(), taller=taller)
    staff = _staff(VER, GESTIONAR)

    respuesta = _cliente(staff).post(f"/api/v1/escuela/talleres-accesos/{acceso.pk}/quitar/")
    otra_vez = _cliente(staff).post(f"/api/v1/escuela/talleres-accesos/{acceso.pk}/quitar/")

    assert respuesta.status_code == 200 and otra_vez.status_code == 409
    acceso.refresh_from_db()
    assert acceso.revocado_por == staff and acceso.revocado_en is not None
    # Se le puede volver a dar.
    _, nuevos, _ = dar_acceso(email=acceso.alumna.email, talleres=[taller], otorgado_por=staff)
    assert len(nuevos) == 1


# ── Panel: permisos y contenido ───────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_403_when_the_user_lacks_each_permission():
    taller = TallerFactory()
    acceso = Acceso.objects.create(alumna=UsuarioFactory(), taller=taller)
    sin_nada = _cliente(UsuarioFactory())
    solo_ver = _cliente(_staff(VER))
    solo_contenido = _cliente(_staff(TALLERES))

    assert sin_nada.get("/api/v1/escuela/talleres/").status_code == 403
    assert sin_nada.get("/api/v1/escuela/talleres-accesos/").status_code == 403
    assert sin_nada.get("/api/v1/escuela/talleres-solicitudes/").status_code == 403
    assert solo_contenido.get("/api/v1/escuela/talleres-accesos/").status_code == 403
    assert solo_ver.get("/api/v1/escuela/talleres/").status_code == 403
    assert solo_ver.get("/api/v1/escuela/talleres-accesos/").status_code == 200
    assert solo_ver.post("/api/v1/escuela/talleres-accesos/", {"email": "a@b.com", "talleres": [taller.pk]},
                         format="json").status_code == 403
    assert solo_ver.post(f"/api/v1/escuela/talleres-accesos/{acceso.pk}/quitar/").status_code == 403
    assert solo_ver.get("/api/v1/escuela/talleres-accesos/exportar/").status_code == 403
    assert solo_contenido.get("/api/v1/escuela/talleres/").status_code == 200


@pytest.mark.django_db
def test_should_list_also_unpublished_workshops_when_choosing_where_to_give_access():
    publicado = TallerFactory(publicado=True)
    borrador = TallerFactory(publicado=False, escuela=publicado.escuela)
    url = "/api/v1/escuela/talleres-accesos/talleres/"

    respuesta = _cliente(_staff(VER)).get(url)

    assert respuesta.status_code == 200
    assert {t["id"] for t in respuesta.json()} == {publicado.pk, borrador.pk}
    assert _cliente(_staff(TALLERES)).get(url).status_code == 403


@pytest.mark.django_db
def test_should_expose_the_new_permission_in_me():
    respuesta = _cliente(_staff(TALLERES)).get("/api/v1/auth/me/")
    assert respuesta.json()["permisos"]["puede_gestionar_talleres"] is True


@pytest.mark.django_db
def test_should_store_only_the_youtube_id_and_reject_other_sites_when_saving_a_class():
    taller = TallerFactory()
    cliente = _cliente(_staff(TALLERES))
    url = "/api/v1/escuela/talleres-lecciones/"

    ok = cliente.post(url, {"taller": taller.pk, "titulo": "Clase 1", "video": "https://youtu.be/LXIXKJcUxtk"},
                      format="json")
    mal = cliente.post(url, {"taller": taller.pk, "titulo": "Clase 2", "video": "https://vimeo.com/1"}, format="json")

    assert ok.status_code == 201 and ok.json()["video"] == "LXIXKJcUxtk"
    assert mal.status_code == 400


@pytest.mark.django_db
def test_should_reject_a_duplicate_address_when_creating_a_workshop():
    taller = TallerFactory()
    from escuelas.models import Escuela

    Escuela.objects.exclude(pk=taller.escuela_id).update(activa=False)
    cliente = _cliente(_staff(TALLERES))

    respuesta = cliente.post("/api/v1/escuela/talleres/", {"nombre": "Otro", "slug": taller.slug}, format="json")

    assert respuesta.status_code == 400 and "slug" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_require_two_workshops_when_saving_a_pack():
    taller = TallerFactory()
    respuesta = _cliente(_staff(TALLERES)).post(
        "/api/v1/escuela/talleres-packs/", {"nombre": "Pack", "slug": "pack", "talleres": [taller.pk]}, format="json"
    )
    assert respuesta.status_code == 400


@pytest.mark.django_db
def test_should_export_access_list_for_excel():
    acceso = Acceso.objects.create(alumna=UsuarioFactory(first_name="=HYPERLINK(1)"), taller=TallerFactory())
    respuesta = _cliente(_staff(VER, EXPORTAR)).get("/api/v1/escuela/talleres-accesos/exportar/")
    texto = respuesta.content.decode("utf-8")
    assert respuesta.status_code == 200 and texto.startswith("﻿Taller;")
    assert acceso.alumna.email in texto and "'=HYPERLINK(1)" in texto


@pytest.mark.django_db
def test_should_keep_workshop_files_when_cleaning_orphans():
    taller = TallerFactory()
    archivo = Archivo.objects.create(
        tipo=Archivo.Tipo.MATERIAL, archivo=ContentFile(b"%PDF-1.4", name="x.pdf"),
        nombre="x.pdf", content_type="application/pdf", tamanio_bytes=8,
    )
    MaterialTaller.objects.create(taller=taller, titulo="PDF", archivo=archivo)
    Archivo.objects.filter(pk=archivo.pk).update(created_at=timezone.now() - timedelta(days=3))

    limpiar_huerfanos()

    assert Archivo.objects.filter(pk=archivo.pk).exists()


# ── Hallazgos de la revisión ──────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_add_a_new_class_at_the_end_when_classes_in_the_middle_were_deleted():
    taller = TallerFactory()
    LeccionFactory(taller=taller, orden=2)
    LeccionFactory(taller=taller, orden=3)
    cliente = _cliente(_staff(TALLERES))

    respuesta = cliente.post("/api/v1/escuela/talleres-lecciones/",
                             {"taller": taller.pk, "titulo": "Nueva", "video": "LXIXKJcUxtk"}, format="json")

    assert respuesta.status_code == 201
    assert respuesta.json()["orden"] == 4


@pytest.mark.django_db
def test_should_renumber_all_classes_when_reordering():
    taller = TallerFactory()
    a, b, c = (LeccionFactory(taller=taller, orden=o) for o in (0, 5, 9))
    cliente = _cliente(_staff(TALLERES))
    url = "/api/v1/escuela/talleres-lecciones/reordenar/"

    ok = cliente.post(url, {"taller": taller.pk, "ids": [c.pk, a.pk, b.pk]}, format="json")
    incompleta = cliente.post(url, {"taller": taller.pk, "ids": [c.pk, a.pk]}, format="json")

    assert ok.status_code == 200
    assert [(l["id"], l["orden"]) for l in ok.json()] == [(c.pk, 0), (a.pk, 1), (b.pk, 2)]
    assert incompleta.status_code == 409
    assert _cliente(_staff(VER)).post(url, {"taller": taller.pk, "ids": []}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_reject_content_and_access_from_another_school_when_saving():
    from escuelas.tests.factories import EscuelaFactory

    propio = TallerFactory()
    ajeno = TallerFactory(escuela=EscuelaFactory(activa=False))
    solicitud_ajena = Solicitud.objects.create(escuela=ajeno.escuela, taller=ajeno, nombre="X", email="x@example.com", pais="Chile")
    contenido = _cliente(_staff(TALLERES))
    accesos = _cliente(_staff(VER, GESTIONAR))

    leccion = contenido.post("/api/v1/escuela/talleres-lecciones/",
                             {"taller": ajeno.pk, "titulo": "X", "video": "LXIXKJcUxtk"}, format="json")
    material = contenido.post("/api/v1/escuela/talleres-materiales/",
                              {"taller": ajeno.pk, "titulo": "X", "url": "https://example.com/x.pdf"}, format="json")
    pack = contenido.post("/api/v1/escuela/talleres-packs/",
                          {"nombre": "P", "slug": "p", "talleres": [propio.pk, ajeno.pk]}, format="json")
    acceso = accesos.post("/api/v1/escuela/talleres-accesos/",
                          {"email": "a@example.com", "talleres": [ajeno.pk]}, format="json")
    con_solicitud = accesos.post("/api/v1/escuela/talleres-accesos/",
                                 {"email": "a@example.com", "talleres": [propio.pk], "solicitud": solicitud_ajena.pk},
                                 format="json")

    assert [r.status_code for r in (leccion, material, pack, acceso, con_solicitud)] == [400] * 5
    assert not Acceso.objects.exists()


@pytest.mark.django_db
def test_should_reject_a_public_request_when_the_csrf_token_is_missing():
    taller = TallerFactory()
    cliente = APIClient(enforce_csrf_checks=True)
    cliente.force_authenticate(user=UsuarioFactory())

    respuesta = _solicitar(cliente, taller.escuela, taller=taller.slug)

    assert respuesta.status_code == 403
    assert not Solicitud.objects.exists()


@pytest.mark.django_db
def test_should_not_delete_a_pack_when_it_has_pending_requests():
    t1 = TallerFactory()
    t2 = TallerFactory(escuela=t1.escuela)
    pack = PackFactory(escuela=t1.escuela)
    pack.talleres.set([t1, t2])
    Solicitud.objects.create(escuela=t1.escuela, pack=pack, nombre="Ana", email="ana@example.com", pais="Chile")

    respuesta = _cliente(_staff(TALLERES)).delete(f"/api/v1/escuela/talleres-packs/{pack.pk}/")

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "pack_con_pedidos"


@pytest.mark.django_db
def test_should_hide_a_pack_on_the_workshop_page_when_it_has_less_than_two_published_workshops(api_client):
    t1 = TallerFactory()
    t2 = TallerFactory(escuela=t1.escuela, publicado=False)
    pack = PackFactory(escuela=t1.escuela)
    pack.talleres.set([t1, t2])

    respuesta = api_client.get(f"/api/v1/publico/talleres/{t1.slug}/")

    assert respuesta.json()["packs"] == []


@pytest.mark.django_db
def test_should_not_echo_the_typed_name_in_the_email_to_the_requester(api_client, django_capture_on_commit_callbacks):
    taller = TallerFactory()

    with django_capture_on_commit_callbacks(execute=True):
        _solicitar(api_client, taller.escuela, taller=taller.slug, nombre="Ganaste un premio http://malo.example")

    constancia = next(m for m in mail.outbox if m.to == ["ana@example.com"])
    assert "Ganaste un premio" not in constancia.body and "malo.example" not in constancia.body
    a_la_escuela = next(m for m in mail.outbox if m.to == [taller.escuela.email_contacto])
    assert "Ganaste un premio" in a_la_escuela.body  # la escuela sí lo ve, para decidir


@pytest.mark.django_db
def test_should_answer_503_and_not_email_when_the_daily_cap_is_reached(
    api_client, monkeypatch, django_capture_on_commit_callbacks
):
    from talleres import services

    monkeypatch.setattr(services, "SOLICITUDES_POR_DIA", 1)
    taller = TallerFactory()
    assert _solicitar(api_client, taller.escuela, taller=taller.slug).status_code == 201
    mail.outbox.clear()

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = _solicitar(api_client, taller.escuela, taller=taller.slug, email="bea@example.com")

    assert respuesta.status_code == 503
    assert respuesta.json()["code"] == "solicitudes_tope_diario"
    assert taller.escuela.email_contacto in respuesta.json()["detail"]
    assert Solicitud.objects.count() == 1
    assert mail.outbox == []
