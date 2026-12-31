"""Residencias y especializaciones (docs/specs/residencias-videos-instagram.md)."""

import threading

import pytest
from django.core import mail
from django.db import connection

from escuelas.tests.factories import EscuelaFactory
from interesadas import services
from interesadas.models import Interesada, Residencia
from interesadas.tests.test_interesadas import _anotar, _cliente, _destacada, _limpiar_limites  # noqa: F401

PANEL = "/api/v1/escuela/residencias/"
AVISAR = "/api/v1/escuela/interesadas/avisar/"


def _residencia(escuela, **extra):
    datos = {"nombre": "Residencia en Tafí del Valle", "fecha": "Septiembre 2027", "lugar": "Tafí del Valle", "visible": True}
    return Residencia.objects.create(escuela=escuela, **{**datos, **extra})


def _publicas(api_client, escuela):
    return api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/residencias/")


@pytest.mark.django_db
def test_should_require_the_offer_permission_to_manage_residencies():
    residencia = _residencia(EscuelaFactory())
    for cliente in (_cliente(), _cliente("puede_editar_pagina", "puede_ver_inscripciones")):
        assert cliente.get(PANEL).status_code == 403
        assert cliente.post(PANEL, {"nombre": "X"}, format="json").status_code == 403
        assert cliente.patch(f"{PANEL}{residencia.pk}/", {"nombre": "X"}, format="json").status_code == 403
        assert cliente.delete(f"{PANEL}{residencia.pk}/").status_code == 403


@pytest.mark.django_db
def test_should_create_a_hidden_residency_and_publish_it_when_marked_visible(api_client):
    escuela = _destacada(inscripcion_abierta=False).curso.escuela
    cliente = _cliente("puede_gestionar_oferta")
    portada = f"/api/v1/publico/escuelas/{escuela.slug}/portada/"

    creada = cliente.post(PANEL, {"nombre": "Especialización"}, format="json")
    assert creada.status_code == 201 and creada.json()["visible"] is False
    assert _publicas(api_client, escuela).json() == []
    assert api_client.get(portada).json()["escuela"]["hay_residencias"] is False

    cliente.patch(f"{PANEL}{creada.json()['id']}/", {"visible": True, "fecha": "A confirmar"}, format="json")
    publica = _publicas(api_client, escuela).json()
    assert [(r["nombre"], r["fecha"]) for r in publica] == [("Especialización", "A confirmar")]
    assert "visible" not in publica[0]
    assert api_client.get(portada).json()["escuela"]["hay_residencias"] is True


@pytest.mark.django_db
def test_should_return_404_when_the_school_is_inactive(api_client):
    assert _publicas(api_client, EscuelaFactory(activa=False)).status_code == 404


@pytest.mark.django_db
def test_should_keep_one_pending_signup_per_list_when_the_same_person_signs_up_everywhere(api_client):
    escuela = _destacada(inscripcion_abierta=False).curso.escuela
    una, otra = _residencia(escuela), _residencia(escuela, nombre="Especialización")
    for residencia in (una.pk, una.pk, otra.pk, None):
        assert _anotar(api_client, escuela, residencia=residencia).json() == {"ok": True}
    assert sorted(i.residencia_id or 0 for i in Interesada.objects.all()) == [0, una.pk, otra.pk]
    assert Interesada.objects.get(residencia=una).edicion is None


@pytest.mark.django_db
def test_should_reject_the_signup_when_the_residency_is_hidden_or_from_another_school(api_client):
    escuela = EscuelaFactory()
    for residencia in (_residencia(escuela, visible=False), _residencia(EscuelaFactory())):
        assert _anotar(api_client, escuela, residencia=residencia.pk).status_code == 400
    assert not Interesada.objects.exists()


@pytest.mark.django_db
def test_should_email_only_that_residency_list_once(django_capture_on_commit_callbacks, api_client):
    escuela = _destacada().curso.escuela
    residencia = _residencia(escuela, descripcion="Tres días de tapiz & telar")
    _anotar(api_client, escuela, residencia=residencia.pk)
    _anotar(api_client, escuela, nombre="Bea", email="bea@example.com")
    cliente = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones")

    with django_capture_on_commit_callbacks(execute=True):
        assert cliente.post(AVISAR, {"residencia": residencia.pk}, format="json").json() == {"avisadas": 1}
    assert [m.to for m in mail.outbox] == [["ana@example.com"]]
    cuerpo = mail.outbox[0].body
    assert "Fecha: Septiembre 2027" in cuerpo and "Lugar: Tafí del Valle" in cuerpo and "tapiz & telar" in cuerpo
    assert mail.outbox[0].reply_to == [escuela.email_contacto]

    with django_capture_on_commit_callbacks(execute=True):
        assert cliente.post(AVISAR, {"residencia": residencia.pk}, format="json").json() == {"avisadas": 0}
        # El aviso de apertura de la formación no toca la lista de la residencia.
        _anotar(api_client, escuela, nombre="Caro", email="caro@example.com", residencia=residencia.pk)
        assert cliente.post(AVISAR).json() == {"avisadas": 1}
    assert mail.outbox[-1].to == ["bea@example.com"] and len(mail.outbox) == 2
    assert Interesada.objects.get(email="caro@example.com").avisada_en is None


@pytest.mark.django_db
@pytest.mark.parametrize("extra", [{"fecha": "  "}, {"visible": False}])
def test_should_not_notify_when_the_residency_is_hidden_or_has_no_date(extra):
    residencia = _residencia(EscuelaFactory(), **extra)
    Interesada.objects.create(escuela=residencia.escuela, residencia=residencia, nombre="Ana", email="ana@example.com")
    cliente = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones")

    estado = cliente.get(f"/api/v1/escuela/interesadas/estado_aviso/?residencia={residencia.pk}").json()
    respuesta = cliente.post(AVISAR, {"residencia": residencia.pk}, format="json")

    assert estado["puede_avisar"] is False and estado["motivo"]
    assert respuesta.status_code == 409 and respuesta.json()["code"] == "residencia_sin_datos"
    assert Interesada.objects.get().avisada_en is None


@pytest.mark.django_db
def test_should_gate_the_residency_notice_and_reject_an_invalid_id():
    residencia = _residencia(EscuelaFactory())
    assert _cliente("puede_ver_inscripciones").post(AVISAR, {"residencia": residencia.pk}, format="json").status_code == 403
    gestion = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones")
    assert gestion.post(AVISAR, {"residencia": "x"}, format="json").status_code == 400
    assert gestion.post(AVISAR, {"residencia": 999999}, format="json").status_code == 404


@pytest.mark.django_db
def test_should_delete_a_residency_only_when_nobody_signed_up():
    escuela = EscuelaFactory()
    con_gente, sola = _residencia(escuela), _residencia(escuela, nombre="Sola")
    Interesada.objects.create(escuela=escuela, residencia=con_gente, nombre="Ana", email="ana@example.com")
    cliente = _cliente("puede_gestionar_oferta")

    respuesta = cliente.delete(f"{PANEL}{con_gente.pk}/")
    assert respuesta.status_code == 409 and respuesta.json()["code"] == "residencia_con_interesadas"
    assert cliente.delete(f"{PANEL}{sola.pk}/").status_code == 204
    assert list(Residencia.objects.all()) == [con_gente]


@pytest.mark.django_db
def test_should_show_and_export_which_list_each_person_is_in():
    escuela = EscuelaFactory()
    residencia = _residencia(escuela, nombre="=SUMA(1)")
    Interesada.objects.create(escuela=escuela, residencia=residencia, nombre="Ana", email="ana@example.com")
    Interesada.objects.create(escuela=escuela, nombre="Bea", email="bea@example.com")
    cliente = _cliente("puede_ver_inscripciones", "puede_exportar_inscripciones")

    lista = {i["nombre"]: i for i in cliente.get("/api/v1/escuela/interesadas/").json()}
    assert lista["Ana"]["residencia"] == residencia.pk and lista["Ana"]["residencia_nombre"] == "=SUMA(1)"
    assert lista["Bea"]["residencia"] is None and lista["Bea"]["residencia_nombre"] is None
    csv = cliente.get("/api/v1/escuela/interesadas/exportar/").content.decode("utf-8-sig")
    assert "'=SUMA(1);Me interesa" in csv and "Formación;Avisame cuando abra" in csv


# ── Instagram ─────────────────────────────────────────────────────────────────


@pytest.mark.django_db
@pytest.mark.parametrize(
    "valor", ["@sapikuna.taller", "sapikuna.taller", "https://www.instagram.com/sapikuna.taller/?hl=es", "instagram.com/sapikuna.taller"]
)
def test_should_save_the_instagram_user_and_expose_its_link(api_client, valor):
    escuela = EscuelaFactory()
    respuesta = _cliente("puede_gestionar_oferta").patch("/api/v1/escuela/datos/", {"instagram_taller": valor}, format="json")
    assert respuesta.status_code == 200 and respuesta.json()["instagram_taller"] == "sapikuna.taller"
    datos = api_client.get(f"/api/v1/publico/escuelas/{escuela.slug}/portada/").json()["escuela"]
    assert datos["instagram_taller"] == "https://www.instagram.com/sapikuna.taller/"
    assert datos["instagram_formacion"] is None


@pytest.mark.django_db
@pytest.mark.parametrize(
    "valor",
    ["https://otro.com/sapikuna", "javascript:alert(1)", "dos palabras", "https://www.instagram.com/p/ABC123/", "https://www.instagram.com/", "x" * 31],
)
def test_should_reject_an_instagram_value_that_is_not_a_profile(valor):
    EscuelaFactory()
    respuesta = _cliente("puede_gestionar_oferta").patch("/api/v1/escuela/datos/", {"instagram_formacion": valor}, format="json")
    assert respuesta.status_code == 400 and "instagram_formacion" in respuesta.json()["errors"]


@pytest.mark.django_db(transaction=True)
def test_should_keep_a_single_signup_when_the_same_person_submits_twice_at_once():
    escuela = EscuelaFactory()
    residencia = _residencia(escuela)
    salida, errores = threading.Barrier(4), []

    def anotarse():
        try:
            salida.wait(timeout=10)
            services.anotar(escuela, "Ana", "ana@example.com", residencia=residencia)
        except Exception as error:
            errores.append(error)
        finally:
            connection.close()

    hilos = [threading.Thread(target=anotarse) for _ in range(4)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    assert errores == []
    assert Interesada.objects.filter(residencia=residencia).count() == 1
