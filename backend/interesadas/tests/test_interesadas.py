import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from rest_framework.test import APIClient

from escuelas.models import Escuela
from escuelas.tests.factories import EdicionFactory, EscuelaFactory
from interesadas.models import Interesada
from usuarios.tests.factories import UsuarioFactory


@pytest.fixture(autouse=True)
def _limpiar_limites():
    # El límite por IP vive en el cache: cada test arranca de cero.
    cache.clear()
    yield
    cache.clear()


def _cliente(*codenames):
    usuario = UsuarioFactory()
    for codename in codenames:
        usuario.user_permissions.add(Permission.objects.get(codename=codename))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def _anotar(api_client, escuela, **datos):
    cuerpo = {"nombre": "Ana Pérez", "email": "ana@example.com", "acepta": True, **datos}
    return api_client.post(f"/api/v1/publico/escuelas/{escuela.slug}/interesadas/", cuerpo, format="json")


def _destacada(inscripcion_abierta=True):
    edicion = EdicionFactory(inscripcion_abierta=inscripcion_abierta)
    Escuela.objects.filter(pk=edicion.curso.escuela_id).update(edicion_destacada=edicion)
    return edicion


@pytest.mark.django_db
def test_should_register_once_and_answer_the_same_when_already_registered(api_client):
    edicion = _destacada(inscripcion_abierta=False)
    escuela = edicion.curso.escuela

    primera = _anotar(api_client, escuela)
    segunda = _anotar(api_client, escuela, nombre="Ana P.", email="ANA@example.com ")

    assert primera.status_code == segunda.status_code == 201
    assert primera.json() == segunda.json() == {"ok": True}
    interesada = Interesada.objects.get()
    assert interesada.nombre == "Ana P." and interesada.email == "ana@example.com" and interesada.edicion == edicion


@pytest.mark.django_db
def test_should_reject_the_signup_when_consent_or_email_is_missing(api_client):
    escuela = EscuelaFactory()
    assert _anotar(api_client, escuela, acepta=False).status_code == 400
    assert _anotar(api_client, escuela, email="no-es-un-email").status_code == 400
    assert not Interesada.objects.exists()


@pytest.mark.django_db
def test_should_return_404_when_the_school_is_inactive(api_client):
    escuela = EscuelaFactory(activa=False)
    assert _anotar(api_client, escuela).status_code == 404


@pytest.mark.django_db
def test_should_email_pending_interested_people_once_when_enrollment_is_open(django_capture_on_commit_callbacks, api_client):
    edicion = _destacada()
    escuela = edicion.curso.escuela
    _anotar(api_client, escuela, nombre="María O'Neil & Cía")
    _anotar(api_client, escuela, nombre="Bea", email="bea@example.com")
    cliente = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones")

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = cliente.post("/api/v1/escuela/interesadas/avisar/")
    assert respuesta.json() == {"avisadas": 2}
    assert sorted(m.to[0] for m in mail.outbox) == ["ana@example.com", "bea@example.com"]
    assert f"/inscripcion/{edicion.slug}" in mail.outbox[0].body
    assert "abrió la inscripción" in mail.outbox[0].subject
    cuerpo_ana = next(m.body for m in mail.outbox if m.to == ["ana@example.com"])
    assert "María O'Neil & Cía" in cuerpo_ana and "&amp;" not in cuerpo_ana and "&#x27;" not in cuerpo_ana

    with django_capture_on_commit_callbacks(execute=True):
        otra_vez = cliente.post("/api/v1/escuela/interesadas/avisar/")
    assert otra_vez.json() == {"avisadas": 0} and len(mail.outbox) == 2

    # Ya avisada, puede volver a anotarse para la próxima cohorte.
    _anotar(api_client, escuela)
    assert Interesada.objects.filter(email="ana@example.com").count() == 2


@pytest.mark.django_db
def test_should_not_email_when_enrollment_is_closed():
    edicion = _destacada(inscripcion_abierta=False)
    Interesada.objects.create(escuela=edicion.curso.escuela, nombre="Ana", email="ana@example.com")
    respuesta = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones").post("/api/v1/escuela/interesadas/avisar/")
    assert respuesta.status_code == 409 and respuesta.json()["code"] == "inscripcion_cerrada"
    assert not Interesada.objects.filter(avisada_en__isnull=False).exists()


@pytest.mark.django_db
def test_should_say_why_it_cannot_notify_before_trying_when_enrollment_is_closed():
    _destacada(inscripcion_abierta=False)
    cliente = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones")

    respuesta = cliente.get("/api/v1/escuela/interesadas/estado_aviso/")

    assert respuesta.status_code == 200
    assert respuesta.json()["puede_avisar"] is False
    assert "inscripción abierta" in respuesta.json()["motivo"]


@pytest.mark.django_db
def test_should_allow_notifying_when_enrollment_is_open():
    _destacada()
    respuesta = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones").get(
        "/api/v1/escuela/interesadas/estado_aviso/"
    )
    assert respuesta.json() == {"puede_avisar": True, "motivo": ""}


@pytest.mark.django_db
def test_should_return_403_for_notify_status_without_manage_permission():
    _destacada()
    assert _cliente("puede_ver_inscripciones").get("/api/v1/escuela/interesadas/estado_aviso/").status_code == 403


@pytest.mark.django_db
def test_should_gate_list_export_notify_and_delete_by_permission():
    escuela = EscuelaFactory()
    interesada = Interesada.objects.create(escuela=escuela, nombre="=HYPERLINK(1)", email="ana@example.com")
    solo_ver = _cliente("puede_ver_inscripciones")

    assert _cliente().get("/api/v1/escuela/interesadas/").status_code == 403
    assert solo_ver.get("/api/v1/escuela/interesadas/").json()[0]["email"] == "ana@example.com"
    assert solo_ver.get("/api/v1/escuela/interesadas/exportar/").status_code == 403
    assert solo_ver.post("/api/v1/escuela/interesadas/avisar/").status_code == 403
    assert solo_ver.delete(f"/api/v1/escuela/interesadas/{interesada.pk}/").status_code == 403

    csv = _cliente("puede_ver_inscripciones", "puede_exportar_inscripciones").get("/api/v1/escuela/interesadas/exportar/")
    assert csv.status_code == 200 and "'=HYPERLINK(1)" in csv.content.decode("utf-8-sig")

    gestion = _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones")
    assert gestion.delete(f"/api/v1/escuela/interesadas/{interesada.pk}/").status_code == 204
    assert not Interesada.objects.exists()


# ── Datos de contacto y WhatsApp ──────────────────────────────────────────────


@pytest.mark.django_db
def test_should_save_the_whatsapp_number_and_expose_its_link_on_the_home(api_client):
    edicion = _destacada()
    cliente = _cliente("puede_gestionar_oferta")
    respuesta = cliente.patch("/api/v1/escuela/datos/", {"whatsapp": "+54 9 381 555-1234"}, format="json")
    assert respuesta.status_code == 200
    assert respuesta.json()["whatsapp_link"] == "https://wa.me/5493815551234"
    portada = api_client.get(f"/api/v1/publico/escuelas/{edicion.curso.escuela.slug}/portada/").json()
    assert portada["escuela"]["whatsapp_link"] == "https://wa.me/5493815551234"


@pytest.mark.django_db
@pytest.mark.parametrize("numero", ["381 555-1234", "+54 9", "+54 9 381 555 1234 99999", "tel:+5493815551234"])
def test_should_reject_whatsapp_numbers_without_country_code_or_incomplete(numero):
    EscuelaFactory()
    respuesta = _cliente("puede_gestionar_oferta").patch("/api/v1/escuela/datos/", {"whatsapp": numero}, format="json")
    assert respuesta.status_code == 400


@pytest.mark.django_db
def test_should_require_the_offer_permission_to_change_contact_data():
    EscuelaFactory()
    assert _cliente("puede_ver_inscripciones").patch("/api/v1/escuela/datos/", {"whatsapp": ""}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_limit_signups_per_ip(api_client):
    escuela = EscuelaFactory()
    for i in range(10):
        assert _anotar(api_client, escuela, email=f"p{i}@example.com").status_code == 201
    assert _anotar(api_client, escuela, email="otra@example.com").status_code == 429


@pytest.mark.django_db
def test_should_ignore_bots_that_fill_the_trap_field(api_client):
    escuela = EscuelaFactory()
    respuesta = _anotar(api_client, escuela, sitio_web="https://spam.example")
    assert respuesta.status_code == 201 and respuesta.json() == {"ok": True}
    assert not Interesada.objects.exists()


@pytest.mark.django_db
def test_should_stop_saving_when_the_daily_cap_is_reached(monkeypatch, api_client):
    from interesadas import services

    monkeypatch.setattr(services, "MAXIMO_POR_DIA", 2)
    escuela = EscuelaFactory()
    for email in ("a@example.com", "b@example.com", "c@example.com"):
        assert _anotar(api_client, escuela, email=email).status_code == 201
    assert Interesada.objects.count() == 2


# ── Tema del sitio ────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_save_the_site_theme_and_expose_it_on_the_home(api_client):
    edicion = _destacada()
    respuesta = _cliente("puede_gestionar_oferta").patch("/api/v1/escuela/datos/", {"tema": "poncho"}, format="json")
    assert respuesta.status_code == 200 and respuesta.json()["tema"] == "poncho"
    portada = api_client.get(f"/api/v1/publico/escuelas/{edicion.curso.escuela.slug}/portada/").json()
    assert portada["escuela"]["tema"] == "poncho"


@pytest.mark.django_db
def test_should_reject_an_unknown_theme():
    EscuelaFactory()
    respuesta = _cliente("puede_gestionar_oferta").patch("/api/v1/escuela/datos/", {"tema": "neon"}, format="json")
    assert respuesta.status_code == 400 and "tema" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_start_with_the_original_theme():
    assert EscuelaFactory().tema == "original"


# ── "Quiero recibir información" ─────────────────────────────────────────────


@pytest.mark.django_db
def test_should_register_an_information_request_and_never_downgrade_it(api_client):
    escuela = EscuelaFactory()
    _anotar(api_client, escuela, motivo="informacion")
    _anotar(api_client, escuela)  # después usa "Avisame cuando abra": sigue con su OK de información
    interesada = Interesada.objects.get()
    assert interesada.motivo == "informacion"


@pytest.mark.django_db
def test_should_upgrade_a_pending_signup_when_it_asks_for_information(api_client):
    escuela = EscuelaFactory()
    _anotar(api_client, escuela)
    _anotar(api_client, escuela, motivo="informacion")
    assert Interesada.objects.get().motivo == "informacion"


@pytest.mark.django_db
def test_should_reject_an_unknown_reason(api_client):
    assert _anotar(api_client, EscuelaFactory(), motivo="spam").status_code == 400


@pytest.mark.django_db
def test_should_export_what_each_person_asked_for():
    escuela = EscuelaFactory()
    Interesada.objects.create(escuela=escuela, nombre="Ana", email="ana@example.com", motivo="informacion")
    csv = _cliente("puede_ver_inscripciones", "puede_exportar_inscripciones").get("/api/v1/escuela/interesadas/exportar/")
    assert "Quiero recibir información" in csv.content.decode("utf-8-sig")


@pytest.mark.django_db
def test_should_tell_information_subscribers_they_will_keep_receiving_news(django_capture_on_commit_callbacks, api_client):
    edicion = _destacada()
    escuela = edicion.curso.escuela
    _anotar(api_client, escuela, motivo="informacion")
    _anotar(api_client, escuela, nombre="Bea", email="bea@example.com")
    with django_capture_on_commit_callbacks(execute=True):
        _cliente("puede_ver_inscripciones", "puede_gestionar_inscripciones").post("/api/v1/escuela/interesadas/avisar/")
    cuerpos = {m.to[0]: m.body for m in mail.outbox}
    assert "seguir escribiendo con novedades" in cuerpos["ana@example.com"]
    assert "solo esta vez" in cuerpos["bea@example.com"]
