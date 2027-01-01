import io
import threading
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, connection
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from actividades import services
from actividades.models import Actividad, Entrega
from archivos.models import Archivo
from archivos.services import limpiar_huerfanos
from campus.models import Modulo
from escuelas.tests.factories import InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from notificaciones.models import Notificacion
from usuarios.tests.factories import UsuarioFactory

PANEL = "/api/v1/escuela/actividades/"
SUBIR = "/api/v1/actividades/archivos/"
ARG = ZoneInfo("America/Argentina/Buenos_Aires")


def _cliente(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)


@pytest.fixture
def plan(db):
    return PlanPagoFactory(edicion__fecha_inicio=date.today(), edicion__fecha_fin=date.today() + timedelta(days=100))


@pytest.fixture
def modulo(plan):
    return Modulo.objects.create(edicion=plan.edicion, titulo="Módulo 1", orden=1)


@pytest.fixture
def alumna(plan):
    return InscripcionFactory(plan=plan, alumna__first_name="Rosario", alumna__last_name="Ibarra").alumna


@pytest.fixture
def marisa(db):
    usuario = UsuarioFactory()
    usuario.user_permissions.add(Permission.objects.get(codename="puede_gestionar_campus"))
    return usuario


@pytest.fixture
def actividad(modulo):
    return Actividad.objects.create(modulo=modulo, titulo="Primer urdido", consigna="Urdí un bastidor.")


def _foto(exif=False):
    salida = io.BytesIO()
    extra = {}
    if exif:
        datos = Image.Exif()
        datos[0x010F] = "MarcaDeCelular"
        extra["exif"] = datos
    Image.new("RGB", (60, 40), (200, 100, 50)).save(salida, format="JPEG", **extra)
    return salida.getvalue()


def _subir(usuario, datos=None, nombre="telar.jpg"):
    archivo = SimpleUploadedFile(nombre, _foto() if datos is None else datos)
    return _cliente(usuario).post(SUBIR, {"archivo": archivo}, format="multipart")


def _entregar(usuario, actividad, **datos):
    return _cliente(usuario).post(f"/api/v1/actividades/{actividad.pk}/entregar/", datos, format="json")


def _corregir(usuario, entrega, **datos):
    cuerpo = {"version": entrega.entregada_en.isoformat(), **datos}
    return _cliente(usuario).post(f"/api/v1/escuela/entregas/{entrega.pk}/corregir/", cuerpo, format="json")


# ── Panel: actividades ────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_403_everywhere_in_the_panel_when_the_permission_is_missing(alumna, actividad):
    _entregar(alumna, actividad, comentario="Listo")
    entrega = Entrega.objects.get()
    cliente = _cliente(alumna)
    assert cliente.get(PANEL).status_code == 403
    assert cliente.post(PANEL, {}, format="json").status_code == 403
    assert cliente.patch(f"{PANEL}{actividad.pk}/", {}, format="json").status_code == 403
    assert cliente.delete(f"{PANEL}{actividad.pk}/").status_code == 403
    assert cliente.get(f"{PANEL}{actividad.pk}/entregas/").status_code == 403
    assert _corregir(alumna, entrega, estado="aprobada").status_code == 403


@pytest.mark.django_db
def test_should_announce_the_activity_only_once_when_it_is_created(marisa, modulo, alumna, plan):
    pendiente = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO).alumna
    cuerpo = {"modulo": modulo.pk, "titulo": "Urdido", "consigna": "Urdí.", "fecha_limite": "2027-04-20"}

    respuesta = _cliente(marisa).post(PANEL, cuerpo, format="json")

    assert respuesta.status_code == 201
    aviso = Notificacion.objects.get()
    assert aviso.usuario == alumna and aviso.usuario != pendiente
    assert aviso.titulo == "Actividad nueva: Urdido" and "20/04/2027" in aviso.texto
    assert aviso.url == f"/mi-formacion/{modulo.edicion_id}"
    _cliente(marisa).patch(f"{PANEL}{respuesta.json()['id']}/", {"titulo": "Urdido 2"}, format="json")
    services.anunciar_actividades()
    assert Notificacion.objects.count() == 1
    assert mail.outbox == []


@pytest.mark.django_db
def test_should_announce_a_hidden_activity_when_it_is_published(marisa, modulo, alumna):
    cuerpo = {"modulo": modulo.pk, "titulo": "Urdido", "consigna": "Urdí.", "publicada": False}
    pk = _cliente(marisa).post(PANEL, cuerpo, format="json").json()["id"]
    assert not Notificacion.objects.exists()
    assert _cliente(alumna).get(f"/api/v1/actividades/ediciones/{modulo.edicion_id}/").json() == []

    _cliente(marisa).patch(f"{PANEL}{pk}/", {"publicada": True}, format="json")
    assert Notificacion.objects.count() == 1


@pytest.mark.django_db
def test_should_announce_on_the_day_the_module_opens(modulo, alumna, actividad):
    abre = timezone.localdate() + timedelta(days=5)
    modulo.disponible_desde = abre
    modulo.save()
    assert services.anunciar_actividades() == 0
    assert _entregar(alumna, actividad, comentario="antes de tiempo").status_code == 404
    assert services.anunciar_actividades(hoy=abre) == 1
    assert Notificacion.objects.filter(usuario=alumna).count() == 1


@pytest.mark.django_db
def test_should_not_delete_an_activity_or_its_module_when_there_are_submissions(marisa, alumna, actividad, modulo):
    _entregar(alumna, actividad, comentario="Listo")
    cliente = _cliente(marisa)

    respuesta = cliente.delete(f"{PANEL}{actividad.pk}/")
    assert (respuesta.status_code, respuesta.json()["code"]) == (409, "actividad_con_entregas")
    respuesta = cliente.delete(f"/api/v1/escuela/campus/modulos/{modulo.pk}/")
    assert (respuesta.status_code, respuesta.json()["code"]) == (409, "modulo_con_entregas")

    vacia = Actividad.objects.create(modulo=modulo, titulo="Vacía", consigna="x")
    assert cliente.delete(f"{PANEL}{vacia.pk}/").status_code == 204


@pytest.mark.django_db
def test_should_not_move_an_activity_to_a_module_of_another_cohort(marisa, actividad):
    otro = Modulo.objects.create(edicion=PlanPagoFactory().edicion, titulo="Otra cohorte")
    respuesta = _cliente(marisa).patch(f"{PANEL}{actividad.pk}/", {"modulo": otro.pk}, format="json")
    assert respuesta.status_code == 400


@pytest.mark.django_db
def test_should_list_counts_submissions_and_who_is_missing(marisa, plan, alumna, actividad):
    falta = InscripcionFactory(plan=plan).alumna
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CANCELADA)
    _entregar(alumna, actividad, comentario="Listo")

    fila = _cliente(marisa).get(f"{PANEL}?edicion={plan.edicion_id}").json()[0]
    assert (fila["total_entregas"], fila["por_corregir"]) == (1, 1)
    detalle = _cliente(marisa).get(f"{PANEL}{actividad.pk}/entregas/").json()
    assert [e["alumna"]["nombre"] for e in detalle["entregas"]] == ["Rosario Ibarra"]
    assert [f["id"] for f in detalle["faltan"]] == [falta.pk]
    assert _cliente(marisa).get(f"{PANEL}?edicion=x").status_code == 400


# ── Alumna ────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_submit_photos_and_notify_the_team_when_the_student_is_confirmed(marisa, alumna, actividad):
    foto = _subir(alumna, _foto(exif=True)).json()
    pdf = _subir(alumna, b"%PDF-1.4 algo", "notas.pdf").json()

    respuesta = _entregar(alumna, actividad, comentario=" Me costó ", archivos=[pdf["id"], foto["id"]])

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["comentario"] == "Me costó" and datos["estado"] == "entregada"
    assert [a["nombre"] for a in datos["archivos"]] == ["notas.pdf", "telar.jpg"]
    assert not Image.open(Archivo.objects.get(pk=foto["id"]).archivo).getexif()
    aviso = Notificacion.objects.get(usuario=marisa)
    assert aviso.titulo == "Rosario Ibarra entregó: Primer urdido"
    assert aviso.url == f"/panel/actividades/{actividad.pk}"
    assert mail.outbox == []  # a la escuela, un resumen por día


@pytest.mark.django_db
def test_should_hide_activities_and_reject_submissions_when_not_confirmed(plan, actividad):
    otra_cohorte = InscripcionFactory().alumna
    pendiente = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO).alumna
    for usuario in (otra_cohorte, pendiente):
        assert _cliente(usuario).get(f"/api/v1/actividades/ediciones/{plan.edicion_id}/").status_code == 404
        assert _entregar(usuario, actividad, comentario="hola").status_code == 404
    assert _subir(pendiente).status_code == 403
    assert APIClient().post(SUBIR).status_code == 403
    assert not Entrega.objects.exists()


@pytest.mark.django_db
def test_should_show_files_only_to_the_owner_and_the_school(marisa, plan, alumna, actividad):
    companera = InscripcionFactory(plan=plan).alumna
    pk = _subir(alumna).json()["id"]
    propia, escuela = f"{SUBIR}{pk}/", f"/api/v1/escuela/entregas/archivos/{pk}/"

    assert _cliente(marisa).get(escuela).status_code == 404  # subido, pero no entregado
    _entregar(alumna, actividad, archivos=[pk])

    assert _cliente(marisa).get(escuela).status_code == 200
    respuesta = _cliente(alumna).get(propia)
    assert respuesta.status_code == 200 and respuesta["Cache-Control"] == "private, no-store"
    assert _cliente(companera).get(propia).status_code == 404
    assert _cliente(companera).get(escuela).status_code == 403
    assert APIClient().get(propia).status_code == 403
    assert APIClient().get(f"/api/v1/publico/fotos/{pk}/").status_code == 404


@pytest.mark.django_db
def test_should_not_expose_a_classmate_submission_in_the_list(plan, alumna, actividad):
    companera = InscripcionFactory(plan=plan).alumna
    _entregar(alumna, actividad, comentario="secreto")
    datos = _cliente(companera).get(f"/api/v1/actividades/ediciones/{plan.edicion_id}/").json()
    assert datos[0]["entrega"] is None


@pytest.mark.django_db
def test_should_reject_files_of_someone_else_or_already_used(plan, alumna, actividad, modulo):
    companera = InscripcionFactory(plan=plan).alumna
    ajeno = _subir(companera).json()["id"]
    assert _entregar(alumna, actividad, archivos=[ajeno]).json()["code"] == "archivo_no_disponible"
    assert not Entrega.objects.exists()

    propio = _subir(alumna).json()["id"]
    _entregar(alumna, actividad, archivos=[propio])
    otra = Actividad.objects.create(modulo=modulo, titulo="Otra", consigna="x")
    assert _entregar(alumna, otra, archivos=[propio]).json()["code"] == "archivo_no_disponible"


@pytest.mark.django_db
@pytest.mark.parametrize("datos", [b"GIF89a....", b"<html><script>alert(1)</script>", b""])
def test_should_reject_when_the_file_is_not_a_photo_or_pdf(alumna, datos):
    assert _subir(alumna, datos, "foto.jpg").status_code == 400
    assert not Archivo.objects.exists()


@pytest.mark.django_db
def test_should_reject_when_the_submission_is_empty_or_has_too_many_files(alumna, actividad):
    assert _entregar(alumna, actividad, comentario="   ").json()["code"] == "entrega_vacia"
    ids = [str(uuid.uuid4()) for _ in range(11)]
    assert _entregar(alumna, actividad, archivos=ids).status_code == 400


@pytest.mark.django_db
def test_should_stop_uploads_when_the_quota_is_reached(alumna, monkeypatch):
    monkeypatch.setattr(services, "MAXIMO_BYTES_POR_ALUMNA", 10)
    assert _subir(alumna).status_code == 201
    assert _subir(alumna).json()["code"] == "cuota_de_archivos"


@pytest.mark.django_db
def test_should_replace_files_and_clean_the_unused_ones(alumna, actividad):
    primera, segunda = _subir(alumna).json()["id"], _subir(alumna).json()["id"]
    _entregar(alumna, actividad, archivos=[primera])
    _entregar(alumna, actividad, archivos=[segunda])

    assert limpiar_huerfanos(timezone.now() + timedelta(days=2)) == 1
    assert [str(a.pk) for a in Archivo.objects.all()] == [segunda]


# ── Fuera de término ──────────────────────────────────────────────────────────


@pytest.mark.django_db
@pytest.mark.parametrize(
    "momento, tarde",
    [
        (datetime(2027, 4, 20, 23, 59, tzinfo=ARG), False),
        (datetime(2027, 4, 21, 0, 1, tzinfo=ARG), True),
    ],
)
def test_should_flag_as_late_only_after_the_end_of_the_day_in_argentina(alumna, actividad, momento, tarde):
    actividad.fecha_limite = date(2027, 4, 20)
    actividad.save()
    entrega = services.entregar(alumna, actividad.pk, comentario="Listo", ahora=momento)
    entrega.refresh_from_db()
    assert entrega.fuera_de_termino is tarde


@pytest.mark.django_db
def test_should_stay_on_time_when_redone_after_the_deadline_but_not_when_first_edited_late(marisa, plan, alumna, actividad):
    actividad.fecha_limite = date(2027, 4, 20)
    actividad.save()
    a_tiempo, tarde = datetime(2027, 4, 19, 12, tzinfo=ARG), datetime(2027, 4, 25, 12, tzinfo=ARG)

    entrega = services.entregar(alumna, actividad.pk, comentario="v1", ahora=a_tiempo)
    services.corregir(entrega, marisa, estado="rehacer", devolucion="Más tensión", version=entrega.entregada_en)
    assert not services.entregar(alumna, actividad.pk, comentario="v2", ahora=tarde).fuera_de_termino

    otra = InscripcionFactory(plan=plan).alumna
    services.entregar(otra, actividad.pk, comentario="vacía", ahora=a_tiempo)
    assert services.entregar(otra, actividad.pk, comentario="la de verdad", ahora=tarde).fuera_de_termino


# ── Corrección ────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_send_the_feedback_once_when_correcting_twice(marisa, alumna, actividad, django_capture_on_commit_callbacks):
    _entregar(alumna, actividad, comentario="Listo")
    entrega = Entrega.objects.get()

    with django_capture_on_commit_callbacks(execute=True):
        for _ in range(2):  # doble clic
            respuesta = _corregir(marisa, entrega, estado="rehacer", devolucion="Más tensión en los bordes.")
            assert respuesta.status_code == 200

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [alumna.email] and "Más tensión en los bordes." in mail.outbox[0].body
    assert Notificacion.objects.get(usuario=alumna).titulo == "Para rehacer: Primer urdido"
    entrega.refresh_from_db()
    assert entrega.corregida_por == marisa


@pytest.mark.django_db
def test_should_require_feedback_only_when_asking_to_redo(marisa, alumna, actividad):
    _entregar(alumna, actividad, comentario="Listo")
    entrega = Entrega.objects.get()
    assert _corregir(marisa, entrega, estado="rehacer", devolucion="  ").json()["code"] == "devolucion_requerida"
    assert _corregir(marisa, entrega, estado="entregada").status_code == 400
    assert _corregir(marisa, entrega, estado="aprobada").status_code == 200


@pytest.mark.django_db
def test_should_reject_the_correction_when_the_student_submitted_again_meanwhile(marisa, alumna, actividad):
    _entregar(alumna, actividad, comentario="v1")
    vista = Entrega.objects.get()
    _entregar(alumna, actividad, comentario="v2")

    respuesta = _corregir(marisa, vista, estado="aprobada")

    assert (respuesta.status_code, respuesta.json()["code"]) == (409, "entrega_cambio")
    assert Entrega.objects.get().estado == Entrega.Estado.ENTREGADA


@pytest.mark.django_db
def test_should_allow_a_new_version_after_redo_and_block_it_after_approval(marisa, alumna, actividad):
    _entregar(alumna, actividad, comentario="v1")
    _corregir(marisa, Entrega.objects.get(), estado="rehacer", devolucion="Más tensión")

    datos = _entregar(alumna, actividad, comentario="v2").json()
    assert datos["estado"] == "entregada" and datos["devolucion"] == "Más tensión"
    assert Notificacion.objects.filter(usuario=marisa, titulo__contains="volvió a entregar").exists()

    _corregir(marisa, Entrega.objects.get(), estado="aprobada", devolucion="¡Muy bien!")
    assert _entregar(alumna, actividad, comentario="v3").json()["code"] == "entrega_aprobada"


# ── Resumen diario ────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_send_one_daily_summary_without_repeating_it(
    marisa, plan, alumna, actividad, django_capture_on_commit_callbacks
):
    otra = InscripcionFactory(plan=plan, alumna__first_name="Lucía", alumna__last_name="Paz").alumna
    corregida = InscripcionFactory(plan=plan, alumna__first_name="Yacorregida").alumna
    for usuario in (alumna, otra, corregida):
        _entregar(usuario, actividad, comentario="Listo")
    _corregir(marisa, Entrega.objects.get(alumna=corregida), estado="aprobada")
    mail.outbox.clear()

    with django_capture_on_commit_callbacks(execute=True):
        assert services.resumir_entregas() == 2
        assert services.resumir_entregas() == 0

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [plan.edicion.curso.escuela.email_contacto]
    assert "2 entregas nuevas" in mail.outbox[0].subject
    cuerpo = mail.outbox[0].body
    assert "Rosario Ibarra" in cuerpo and "Lucía Paz" in cuerpo and "Yacorregida" not in cuerpo

    _entregar(alumna, actividad, comentario="v2")
    assert services.resumir_entregas() == 1


@pytest.mark.django_db
def test_should_keep_names_in_one_line_when_they_have_line_breaks(alumna, actividad, django_capture_on_commit_callbacks):
    alumna.first_name = "Ana\n\nEntrá a http://malo.example"
    alumna.save()
    _entregar(alumna, actividad, comentario="Listo")
    with django_capture_on_commit_callbacks(execute=True):
        services.resumir_entregas()
    assert "- Ana Entrá a http://malo.example Ibarra\n" in mail.outbox[0].body


# ── Correcciones de la revisión ───────────────────────────────────────────────


@pytest.mark.django_db
def test_should_not_announce_again_when_saved_from_a_stale_copy(alumna, actividad):
    vieja = Actividad.objects.get(pk=actividad.pk)
    services.anunciar_actividades()
    services.actualizar_actividad(vieja, {"titulo": "Otro título"})
    assert Notificacion.objects.count() == 1


@pytest.mark.django_db
def test_should_announce_when_the_module_is_opened_from_the_panel(marisa, alumna, actividad, modulo):
    modulo.disponible_desde = timezone.localdate() + timedelta(days=30)
    modulo.save()
    _cliente(marisa).patch(f"/api/v1/escuela/campus/modulos/{modulo.pk}/", {"disponible_desde": None}, format="json")
    assert Notificacion.objects.get().usuario == alumna


@pytest.mark.django_db
def test_should_notify_the_team_once_when_the_student_edits_before_the_correction(marisa, alumna, actividad):
    for texto in ("v1", "v2", "v3"):
        _entregar(alumna, actividad, comentario=texto)
    assert Notificacion.objects.filter(usuario=marisa).count() == 1


@pytest.mark.django_db
def test_should_keep_a_hidden_activity_visible_only_for_who_already_submitted(plan, alumna, actividad):
    companera = InscripcionFactory(plan=plan).alumna
    _entregar(alumna, actividad, comentario="v1")
    actividad.publicada = False
    actividad.save()
    url = f"/api/v1/actividades/ediciones/{plan.edicion_id}/"
    assert len(_cliente(alumna).get(url).json()) == 1
    assert _cliente(companera).get(url).json() == []
    assert _entregar(companera, actividad, comentario="x").status_code == 404
    assert _entregar(alumna, actividad, comentario="v2").status_code == 200


@pytest.mark.django_db
def test_should_keep_the_title_in_one_line(marisa, modulo):
    cuerpo = {"modulo": modulo.pk, "titulo": "Primer\nurdido", "consigna": "x"}
    assert _cliente(marisa).post(PANEL, cuerpo, format="json").json()["titulo"] == "Primer urdido"


# ── Concurrencia ──────────────────────────────────────────────────────────────


@pytest.mark.django_db(transaction=True)
def test_should_keep_a_single_submission_when_sent_twice_at_once(alumna, actividad):
    barrera, errores = threading.Barrier(2), []

    def enviar(texto):
        try:
            barrera.wait()
            services.entregar(alumna, actividad.pk, comentario=texto)
        except Exception as error:
            errores.append(error)
        finally:
            connection.close()

    hilos = [threading.Thread(target=enviar, args=(t,)) for t in ("a", "b")]
    [h.start() for h in hilos]
    [h.join() for h in hilos]

    assert errores == []
    assert Entrega.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_should_continue_the_cleanup_when_a_file_is_submitted_meanwhile(alumna, actividad, monkeypatch):
    from archivos import services as archivos

    usado, suelto = _subir(alumna).json()["id"], _subir(alumna).json()["id"]
    original = archivos._borrar

    def borrar(archivo):
        # Se entrega entre que se eligió para borrar y que se borra.
        if str(archivo.pk) == usado:
            entrega = Entrega.objects.create(
                actividad=actividad, alumna=alumna, entregada_en=timezone.now(), para_termino_en=timezone.now()
            )
            entrega.archivos.create(archivo_id=usado)
            raise IntegrityError("foreign key")
        original(archivo)

    monkeypatch.setattr(archivos, "_borrar", borrar)
    assert limpiar_huerfanos(timezone.now() + timedelta(days=2)) == 1
    assert not Archivo.objects.filter(pk=suelto).exists()
    assert Archivo.objects.filter(pk=usado).exists()
