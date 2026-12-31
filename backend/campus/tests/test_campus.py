from datetime import date, datetime, timedelta

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from campus.models import Clase, Material, Modulo
from escuelas.tests.factories import EdicionFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from pagos.models import Pago
from usuarios.tests.factories import UsuarioFactory

ESCUELA = "/api/v1/escuela/campus"


def _staff_cliente(con_permiso=True):
    usuario = UsuarioFactory()
    if con_permiso:
        usuario.user_permissions.add(Permission.objects.get(codename="puede_gestionar_campus"))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def _cliente_de(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def _inicio(dias=10, hora=18):
    return timezone.make_aware(datetime.combine(date.today() + timedelta(days=dias), datetime.min.time())) + timedelta(hours=hora)


def _clase(edicion, **extra):
    datos = {"edicion": edicion, "tipo": Clase.Tipo.VIRTUAL, "titulo": "Clase 1", "inicio": _inicio(),
             "link_reunion": "https://meet.google.com/abc-defg-hij"}
    datos.update(extra)
    return Clase.objects.create(**datos)


# ── Mi formación (alumna) ─────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_show_calendar_material_and_whatsapp_to_a_confirmed_student():
    plan = PlanPagoFactory()
    edicion = plan.edicion
    edicion.link_whatsapp = "https://chat.whatsapp.com/grupo"
    edicion.save()
    inscripcion = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    abierto = Modulo.objects.create(edicion=edicion, titulo="Cátedra A", orden=1)
    Material.objects.create(modulo=abierto, titulo="Lectura 1", url="https://drive.google.com/abierto")
    cerrado = Modulo.objects.create(edicion=edicion, titulo="Cátedra B", orden=2, disponible_desde=date.today() + timedelta(days=30))
    Material.objects.create(modulo=cerrado, titulo="Lectura secreta", url="https://drive.google.com/cerrado")
    _clase(edicion)

    datos = _cliente_de(inscripcion.alumna).get(f"/api/v1/campus/ediciones/{edicion.pk}/").json()

    assert datos["edicion"]["link_whatsapp"] == "https://chat.whatsapp.com/grupo"
    assert datos["clases"][0]["link_reunion"].startswith("https://meet.google.com/")
    assert datos["modulos"][0]["materiales"][0]["url"] == "https://drive.google.com/abierto"
    assert datos["modulos"][1]["disponible"] is False
    assert "drive.google.com/cerrado" not in str(datos)


@pytest.mark.django_db
def test_should_keep_access_with_an_overdue_installment():
    plan = PlanPagoFactory()
    inscripcion = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    Pago.objects.create(inscripcion=inscripcion, concepto=Pago.Concepto.CUOTA, numero_cuota=2, monto=1, moneda="ARS",
                        vencimiento=date.today() - timedelta(days=40))
    respuesta = _cliente_de(inscripcion.alumna).get(f"/api/v1/campus/ediciones/{plan.edicion_id}/")
    assert respuesta.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("estado", ["pendiente_pago", "lista_espera", "vencida", "cancelada"])
def test_should_return_404_when_the_enrollment_is_not_confirmed(estado):
    inscripcion = InscripcionFactory(estado=estado)
    respuesta = _cliente_de(inscripcion.alumna).get(f"/api/v1/campus/ediciones/{inscripcion.edicion_id}/")
    assert respuesta.status_code == 404


@pytest.mark.django_db
def test_should_return_404_for_someone_without_an_enrollment_and_403_for_anonymous(api_client):
    edicion = EdicionFactory()
    assert _cliente_de(UsuarioFactory()).get(f"/api/v1/campus/ediciones/{edicion.pk}/").status_code == 404
    assert api_client.get(f"/api/v1/campus/ediciones/{edicion.pk}/").status_code in (401, 403)


@pytest.mark.django_db
def test_should_hide_the_meeting_link_of_a_cancelled_class():
    plan = PlanPagoFactory()
    inscripcion = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    _clase(plan.edicion, cancelada=True)
    datos = _cliente_de(inscripcion.alumna).get(f"/api/v1/campus/ediciones/{plan.edicion_id}/").json()
    assert datos["clases"][0]["cancelada"] is True and datos["clases"][0]["link_reunion"] == ""


# ── Gestión (escuela) ─────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_403_without_the_campus_permission():
    edicion = EdicionFactory()
    cliente = _staff_cliente(con_permiso=False)
    assert cliente.get(f"{ESCUELA}/clases/?edicion={edicion.pk}").status_code == 403
    assert cliente.post(f"{ESCUELA}/modulos/", {"edicion": edicion.pk, "titulo": "x"}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_create_modules_materials_and_classes():
    edicion = EdicionFactory()
    cliente = _staff_cliente()
    modulo = cliente.post(f"{ESCUELA}/modulos/", {"edicion": edicion.pk, "titulo": "Cátedra A"}, format="json").json()
    material = cliente.post(
        f"{ESCUELA}/materiales/",
        {"modulo": modulo["id"], "titulo": "Lectura", "url": "https://drive.google.com/x"},
        format="json",
    )
    clase = cliente.post(
        f"{ESCUELA}/clases/",
        {"edicion": edicion.pk, "modulo": modulo["id"], "tipo": "presencial", "titulo": "Encuentro 1",
         "inicio": _inicio().isoformat(), "lugar": "Taller Sapikuna"},
        format="json",
    )
    assert material.status_code == 201 and clase.status_code == 201
    assert mail.outbox == []  # crear no avisa por defecto


@pytest.mark.django_db
def test_should_reject_links_that_are_not_https():
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="M")
    respuesta = _staff_cliente().post(
        f"{ESCUELA}/materiales/", {"modulo": modulo.pk, "titulo": "x", "url": "http://inseguro.com"}, format="json"
    )
    assert respuesta.status_code == 400
    assert "url" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_reject_a_module_from_another_cohort():
    edicion = EdicionFactory()
    ajeno = Modulo.objects.create(edicion=EdicionFactory(), titulo="Ajeno")
    respuesta = _staff_cliente().post(
        f"{ESCUELA}/clases/",
        {"edicion": edicion.pk, "modulo": ajeno.pk, "tipo": "virtual", "titulo": "x", "inicio": _inicio().isoformat()},
        format="json",
    )
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "modulo_otra_edicion"


@pytest.mark.django_db
def test_should_email_confirmed_students_when_a_class_moves(django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()
    confirmadas = [InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA) for _ in range(2)]
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA)
    clase = _clase(plan.edicion)
    nuevo = clase.inicio + timedelta(days=7)

    with django_capture_on_commit_callbacks(execute=True):
        respuesta = _staff_cliente().patch(f"{ESCUELA}/clases/{clase.pk}/", {"inicio": nuevo.isoformat()}, format="json")

    assert respuesta.json()["avisos_enviados"] == 2
    assert sorted(m.to[0] for m in mail.outbox) == sorted(i.alumna.email for i in confirmadas)
    assert "cambió una clase" in mail.outbox[0].subject
    assert "Era el" in mail.outbox[0].body and "ahora es el" in mail.outbox[0].body
    assert f"/mi-formacion/{plan.edicion_id}" in mail.outbox[0].body


@pytest.mark.django_db
def test_should_email_when_a_class_is_cancelled_and_not_for_a_title_fix(django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    clase = _clase(plan.edicion)
    cliente = _staff_cliente()

    with django_capture_on_commit_callbacks(execute=True):
        cliente.patch(f"{ESCUELA}/clases/{clase.pk}/", {"titulo": "Clase 1: urdido"}, format="json")
    assert mail.outbox == []
    with django_capture_on_commit_callbacks(execute=True):
        cliente.patch(f"{ESCUELA}/clases/{clase.pk}/", {"cancelada": True}, format="json")

    assert len(mail.outbox) == 1 and "se suspendió" in mail.outbox[0].subject


@pytest.mark.django_db
def test_should_not_email_when_asked_not_to(django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    clase = _clase(plan.edicion)
    with django_capture_on_commit_callbacks(execute=True):
        _staff_cliente().patch(
            f"{ESCUELA}/clases/{clase.pk}/?avisar=false", {"inicio": (clase.inicio + timedelta(hours=1)).isoformat()}, format="json"
        )
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_not_delete_classes():
    clase = _clase(EdicionFactory())
    assert _staff_cliente().delete(f"{ESCUELA}/clases/{clase.pk}/").status_code == 405


@pytest.mark.django_db
def test_should_save_the_whatsapp_link_from_the_offer_configuration():
    edicion = EdicionFactory()
    staff = UsuarioFactory()
    staff.user_permissions.add(Permission.objects.get(codename="puede_gestionar_oferta"))
    respuesta = _cliente_de(staff).patch(
        f"/api/v1/escuela/ediciones/{edicion.pk}/", {"link_whatsapp": "https://chat.whatsapp.com/abc"}, format="json"
    )
    assert respuesta.status_code == 200
    edicion.refresh_from_db()
    assert edicion.link_whatsapp == "https://chat.whatsapp.com/abc"


@pytest.mark.django_db
def test_should_not_email_when_only_the_seconds_differ(django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    clase = _clase(plan.edicion, inicio=_inicio() + timedelta(seconds=30))
    with django_capture_on_commit_callbacks(execute=True):
        respuesta = _staff_cliente().patch(
            f"{ESCUELA}/clases/{clase.pk}/",
            {"inicio": clase.inicio.replace(second=0).isoformat(), "link_grabacion": "https://drive.google.com/g"},
            format="json",
        )
    assert respuesta.json()["avisos_enviados"] == 0
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_email_when_the_meeting_link_changes(django_capture_on_commit_callbacks):
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    clase = _clase(plan.edicion)
    with django_capture_on_commit_callbacks(execute=True):
        _staff_cliente().patch(f"{ESCUELA}/clases/{clase.pk}/", {"link_reunion": "https://meet.google.com/nuevo"}, format="json")
    assert len(mail.outbox) == 1


@pytest.mark.django_db
def test_should_not_move_material_to_another_cohort():
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="A")
    ajeno = Modulo.objects.create(edicion=EdicionFactory(), titulo="B")
    material = Material.objects.create(modulo=modulo, titulo="x", url="https://drive.google.com/x")
    respuesta = _staff_cliente().patch(f"{ESCUELA}/materiales/{material.pk}/", {"modulo": ajeno.pk}, format="json")
    assert respuesta.status_code == 400
    material.refresh_from_db()
    assert material.modulo_id == modulo.pk


@pytest.mark.django_db
def test_should_list_cohorts_for_the_campus_panel_only_with_permission():
    edicion = EdicionFactory()
    assert _staff_cliente(con_permiso=False).get(f"{ESCUELA}/ediciones/").status_code == 403
    datos = _staff_cliente().get(f"{ESCUELA}/ediciones/").json()
    assert datos[0]["id"] == edicion.pk and datos[0]["curso"] == edicion.curso.nombre


@pytest.mark.django_db
def test_should_reject_a_whatsapp_link_without_https():
    edicion = EdicionFactory()
    staff = UsuarioFactory()
    staff.user_permissions.add(Permission.objects.get(codename="puede_gestionar_oferta"))
    respuesta = _cliente_de(staff).patch(
        f"/api/v1/escuela/ediciones/{edicion.pk}/", {"link_whatsapp": "http://chat.whatsapp.com/abc"}, format="json"
    )
    assert respuesta.status_code == 400


# ── Detalle semanal (programa para inscriptas) ────────────────────────────────

SEMANAS = [
    {"titulo": "Semana 1 · 6 hs", "contenidos": ["Cát. A: del hilo a la estructura", "  ", "Cát. B: vocabulario del NOA"]},
    {"titulo": "Semana 2 · Presencial", "contenidos": ["Taller: bastidor cuadrado"]},
]


@pytest.mark.django_db
def test_should_drop_blank_lines_when_saving_the_weekly_detail_of_a_module():
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="Módulo 1")
    respuesta = _staff_cliente().patch(f"{ESCUELA}/modulos/{modulo.pk}/", {"semanas": SEMANAS}, format="json")
    assert respuesta.status_code == 200
    modulo.refresh_from_db()
    assert modulo.semanas[0] == {"titulo": "Semana 1 · 6 hs",
                                 "contenidos": ["Cát. A: del hilo a la estructura", "Cát. B: vocabulario del NOA"]}
    assert len(modulo.semanas) == 2


@pytest.mark.django_db
def test_should_reject_the_weekly_detail_when_a_week_has_no_title_or_there_are_too_many():
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="Módulo 1")
    cliente = _staff_cliente()
    sin_titulo = cliente.patch(f"{ESCUELA}/modulos/{modulo.pk}/", {"semanas": [{"contenidos": ["x"]}]}, format="json")
    demasiadas = cliente.patch(
        f"{ESCUELA}/modulos/{modulo.pk}/", {"semanas": [{"titulo": f"S{i}"} for i in range(13)]}, format="json"
    )
    assert sin_titulo.status_code == 400 and demasiadas.status_code == 400
    modulo.refresh_from_db()
    assert modulo.semanas == []


@pytest.mark.django_db
def test_should_not_let_edit_the_weekly_detail_without_the_campus_permission():
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="Módulo 1")
    respuesta = _staff_cliente(con_permiso=False).patch(
        f"{ESCUELA}/modulos/{modulo.pk}/", {"semanas": SEMANAS}, format="json"
    )
    assert respuesta.status_code == 403
    modulo.refresh_from_db()
    assert modulo.semanas == []


@pytest.mark.django_db
def test_should_show_the_weekly_detail_to_a_confirmed_student_even_before_the_material_opens():
    plan = PlanPagoFactory()
    inscripcion = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    Modulo.objects.create(edicion=plan.edicion, titulo="Módulo 2", semanas=SEMANAS,
                          disponible_desde=date.today() + timedelta(days=30))
    datos = _cliente_de(inscripcion.alumna).get(f"/api/v1/campus/ediciones/{plan.edicion_id}/").json()
    assert datos["modulos"][0]["disponible"] is False
    assert datos["modulos"][0]["semanas"][1]["titulo"] == "Semana 2 · Presencial"


@pytest.mark.django_db
@pytest.mark.parametrize("estado", ["pendiente_pago", "lista_espera"])
def test_should_not_reveal_the_weekly_detail_when_the_enrollment_is_not_confirmed(estado):
    inscripcion = InscripcionFactory(estado=estado)
    Modulo.objects.create(edicion=inscripcion.edicion, titulo="Módulo 1", semanas=SEMANAS)
    respuesta = _cliente_de(inscripcion.alumna).get(f"/api/v1/campus/ediciones/{inscripcion.edicion_id}/")
    assert respuesta.status_code == 404
    assert "bastidor cuadrado" not in respuesta.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("semanas", [
    None,
    "Semana 1",
    [{"titulo": "Semana 1", "contenidos": [3]}],
    [{"titulo": "Semana 1", "contenidos": "texto suelto"}],
    [{"titulo": "x" * 121}],
    [{"titulo": "Semana 1", "contenidos": ["x" * 601]}],
    [{"titulo": "Semana\x00 1"}],
    [{"titulo": "Semana 1", "contenidos": ["con \x00 nulo"]}],
    [{"titulo": "Semana 1", "contenidos": [""] * 61}],
])
def test_should_return_400_when_the_weekly_detail_is_malformed(semanas):
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="Módulo 1")
    respuesta = _staff_cliente().patch(f"{ESCUELA}/modulos/{modulo.pk}/", {"semanas": semanas}, format="json")
    assert respuesta.status_code == 400
    modulo.refresh_from_db()
    assert modulo.semanas == []


@pytest.mark.django_db
def test_should_not_reveal_the_weekly_detail_when_anonymous(api_client):
    modulo = Modulo.objects.create(edicion=EdicionFactory(), titulo="Módulo 1", semanas=SEMANAS)
    respuesta = api_client.get(f"/api/v1/campus/ediciones/{modulo.edicion_id}/")
    assert respuesta.status_code in (401, 403)
    assert "bastidor cuadrado" not in respuesta.content.decode()


@pytest.mark.django_db
def test_should_also_notify_in_the_platform_when_a_class_changes():
    from notificaciones.models import Notificacion

    plan = PlanPagoFactory()
    alumna = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA).alumna
    clase = _clase(plan.edicion)

    _staff_cliente().patch(f"{ESCUELA}/clases/{clase.pk}/", {"cancelada": True}, format="json")

    aviso = Notificacion.objects.get()
    assert aviso.usuario == alumna and aviso.titulo == "Se suspendió una clase: Clase 1"
    assert aviso.url == f"/mi-formacion/{plan.edicion_id}"
