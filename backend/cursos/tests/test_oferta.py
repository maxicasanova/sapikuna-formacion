from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth.models import Permission
from django.utils import timezone
from rest_framework.test import APIClient

from cursos.models import Curso, Edicion, PlanPago
from escuelas.tests.factories import CursoFactory, EdicionFactory, EscuelaFactory, InscripcionFactory, PlanPagoFactory
from inscripciones.models import Inscripcion
from usuarios.tests.factories import UsuarioFactory

BASE = "/api/v1/escuela"


def _cliente(con_permiso=True):
    usuario = UsuarioFactory()
    if con_permiso:
        usuario.user_permissions.add(Permission.objects.get(codename="puede_gestionar_oferta"))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


# ── Permisos ──────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_403_without_the_offer_permission():
    plan = PlanPagoFactory()
    cliente = _cliente(con_permiso=False)
    assert cliente.get(f"{BASE}/cursos/").status_code == 403
    assert cliente.patch(f"{BASE}/planes/{plan.pk}/", {"nombre": "x"}, format="json").status_code == 403
    assert cliente.post(f"{BASE}/ediciones/", {}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_expose_the_permission_in_me():
    usuario = UsuarioFactory()
    usuario.user_permissions.add(Permission.objects.get(codename="puede_gestionar_oferta"))
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    assert cliente.get("/api/v1/auth/me/").json()["permisos"]["puede_gestionar_oferta"] is True


@pytest.mark.django_db
def test_should_not_allow_deleting_anything():
    plan = PlanPagoFactory()
    cliente = _cliente()
    assert cliente.delete(f"{BASE}/planes/{plan.pk}/").status_code == 405
    assert cliente.delete(f"{BASE}/ediciones/{plan.edicion_id}/").status_code == 405


# ── Curso ─────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_update_course_texts_and_publication():
    curso = CursoFactory(publicado=False)
    respuesta = _cliente().patch(
        f"{BASE}/cursos/{curso.pk}/", {"bajada": "Un año de telar", "publicado": True, "slug": "otro"}, format="json"
    )
    assert respuesta.status_code == 200
    curso.refresh_from_db()
    assert curso.bajada == "Un año de telar" and curso.publicado is True
    assert curso.slug != "otro"  # el slug no se edita


@pytest.mark.django_db
def test_should_create_an_unpublished_course_in_the_active_school():
    escuela = EscuelaFactory()
    respuesta = _cliente().post(
        f"{BASE}/cursos/",
        {"nombre": "Seminario de Tintes Añil", "modalidad": "presencial", "publicado": True, "slug": "otro"},
        format="json",
    )
    assert respuesta.status_code == 201
    curso = Curso.objects.get(pk=respuesta.json()["id"])
    assert curso.escuela == escuela and curso.slug == "seminario-de-tintes-anil"
    assert curso.modalidad == "presencial"
    assert curso.publicado is False  # nace sin publicar aunque se pida lo contrario


@pytest.mark.django_db
def test_should_give_a_different_address_when_the_course_name_is_repeated():
    EscuelaFactory()
    cliente = _cliente()
    slugs = [cliente.post(f"{BASE}/cursos/", {"nombre": "Tintes"}, format="json").json()["slug"] for _ in range(3)]
    assert slugs == ["tintes", "tintes-2", "tintes-3"]


@pytest.mark.django_db
def test_should_create_a_course_when_the_name_has_no_letters_and_is_very_long():
    EscuelaFactory()
    cliente = _cliente()
    assert cliente.post(f"{BASE}/cursos/", {"nombre": "¡¡!!"}, format="json").json()["slug"] == "formacion"
    largos = [cliente.post(f"{BASE}/cursos/", {"nombre": "a" * 200}, format="json") for _ in range(2)]
    assert [r.status_code for r in largos] == [201, 201]
    assert largos[0].json()["slug"] != largos[1].json()["slug"]
    assert cliente.post(f"{BASE}/cursos/", {"nombre": ""}, format="json").status_code == 400


@pytest.mark.django_db(transaction=True)
def test_should_not_repeat_the_address_when_two_courses_are_created_at_once():
    import threading

    from django.db import connection

    from cursos import oferta

    EscuelaFactory()
    barrera = threading.Barrier(4)
    errores = []

    def crear():
        try:
            barrera.wait()
            oferta.crear_curso({"nombre": "Tintes"})
        except Exception as error:
            errores.append(repr(error))
        finally:
            connection.close()

    hilos = [threading.Thread(target=crear) for _ in range(4)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert errores == []
    assert set(Curso.objects.values_list("slug", flat=True)) == {"tintes", "tintes-2", "tintes-3", "tintes-4"}


@pytest.mark.django_db
def test_should_return_403_when_creating_a_course_without_permission():
    EscuelaFactory()
    assert _cliente(con_permiso=False).post(f"{BASE}/cursos/", {"nombre": "Tintes"}, format="json").status_code == 403
    assert Curso.objects.count() == 0


@pytest.mark.django_db
def test_should_return_409_when_creating_a_course_without_an_active_school():
    EscuelaFactory(activa=False)
    respuesta = _cliente().post(f"{BASE}/cursos/", {"nombre": "Tintes"}, format="json")
    assert respuesta.status_code == 409 and respuesta.json()["code"] == "sin_escuela"


# ── Cohortes ──────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_create_and_update_a_cohort():
    curso = CursoFactory()
    cliente = _cliente()
    respuesta = cliente.post(
        f"{BASE}/ediciones/",
        {"curso": curso.pk, "nombre": "Cohorte 2028", "slug": "diplomatura-2028",
         "fecha_inicio": "2028-04-03", "fecha_fin": "2028-09-15", "cupo": None},
        format="json",
    )
    assert respuesta.status_code == 201
    edicion_id = respuesta.json()["id"]

    respuesta = cliente.patch(
        f"{BASE}/ediciones/{edicion_id}/", {"fecha_inicio": "2028-04-10", "inscripcion_abierta": True}, format="json"
    )
    assert respuesta.status_code == 200
    edicion = Edicion.objects.get(pk=edicion_id)
    assert edicion.fecha_inicio == date(2028, 4, 10) and edicion.inscripcion_abierta is True


@pytest.mark.django_db
def test_should_build_the_address_of_a_cohort_and_keep_enrollment_closed():
    curso = CursoFactory(slug="tintes")
    datos = {"curso": curso.pk, "nombre": "Otoño", "fecha_inicio": "2028-04-03", "fecha_fin": "2028-05-15"}
    cliente = _cliente()
    primera = cliente.post(f"{BASE}/ediciones/", datos, format="json")
    segunda = cliente.post(f"{BASE}/ediciones/", datos, format="json")
    assert primera.status_code == segunda.status_code == 201
    assert [primera.json()["slug"], segunda.json()["slug"]] == ["tintes-2028", "tintes-2028-2"]
    assert primera.json()["inscripcion_abierta"] is False


@pytest.mark.django_db
def test_should_reject_an_end_date_before_the_start():
    edicion = EdicionFactory(fecha_inicio=date(2027, 4, 5), fecha_fin=date(2027, 9, 17))
    respuesta = _cliente().patch(f"{BASE}/ediciones/{edicion.pk}/", {"fecha_fin": "2027-03-01"}, format="json")
    assert respuesta.status_code == 400
    assert "fecha_fin" in respuesta.json()["errors"]


@pytest.mark.django_db
def test_should_not_lower_the_quota_below_occupied_places():
    plan = PlanPagoFactory(edicion__cupo=10)
    for _ in range(3):
        InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    cliente = _cliente()

    respuesta = cliente.patch(f"{BASE}/ediciones/{plan.edicion_id}/", {"cupo": 2}, format="json")
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "cupo_menor_que_ocupados"

    assert cliente.patch(f"{BASE}/ediciones/{plan.edicion_id}/", {"cupo": 3}, format="json").status_code == 200
    assert cliente.patch(f"{BASE}/ediciones/{plan.edicion_id}/", {"cupo": None}, format="json").status_code == 200


@pytest.mark.django_db
def test_should_not_change_the_address_of_a_cohort_with_enrollments():
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan)
    respuesta = _cliente().patch(f"{BASE}/ediciones/{plan.edicion_id}/", {"slug": "otra-direccion"}, format="json")
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "slug_con_inscripciones"


@pytest.mark.django_db
def test_should_not_move_a_cohort_to_another_course():
    edicion = EdicionFactory()
    otro = CursoFactory()
    _cliente().patch(f"{BASE}/ediciones/{edicion.pk}/", {"curso": otro.pk}, format="json")
    edicion.refresh_from_db()
    assert edicion.curso_id != otro.pk


# ── Planes ────────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_create_a_plan_validated_by_its_rules():
    edicion = EdicionFactory()
    cliente = _cliente()
    invalido = cliente.post(
        f"{BASE}/planes/",
        {"edicion": edicion.pk, "nombre": "Cuotas", "tipo": "cuotas", "monto_cuota": "100000", "cantidad_cuotas": 1},
        format="json",
    )
    assert invalido.status_code == 400
    assert "cantidad_cuotas" in invalido.json()["errors"]

    valido = cliente.post(
        f"{BASE}/planes/",
        {"edicion": edicion.pk, "nombre": "6 cuotas", "tipo": "cuotas", "monto_cuota": "100000",
         "cantidad_cuotas": 6, "fecha_primera_cuota": "2027-04-10"},
        format="json",
    )
    assert valido.status_code == 201
    assert valido.json()["total"] == "600000.00"


@pytest.mark.django_db
def test_should_change_the_price_of_a_plan_without_enrollments():
    plan = PlanPagoFactory(monto_cuota=Decimal("1.00"))
    respuesta = _cliente().patch(f"{BASE}/planes/{plan.pk}/", {"monto_cuota": "670000.00"}, format="json")
    assert respuesta.status_code == 200
    plan.refresh_from_db()
    assert plan.monto_cuota == Decimal("670000.00")


@pytest.mark.django_db
def test_should_not_change_the_price_of_a_plan_with_enrollments_but_allow_the_rest():
    plan = PlanPagoFactory(monto_cuota=Decimal("500000.00"))
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    cliente = _cliente()

    precio = cliente.patch(f"{BASE}/planes/{plan.pk}/", {"monto_cuota": "600000.00"}, format="json")
    assert precio.status_code == 409
    assert precio.json()["code"] == "plan_con_inscripciones"

    # Mismo valor que ya tiene: no cuenta como cambio.
    assert cliente.patch(f"{BASE}/planes/{plan.pk}/", {"monto_cuota": "500000.00"}, format="json").status_code == 200
    resto = cliente.patch(f"{BASE}/planes/{plan.pk}/", {"nombre": "Pago único (anterior)", "activo": False}, format="json")
    assert resto.status_code == 200
    plan.refresh_from_db()
    assert plan.activo is False and plan.monto_cuota == Decimal("500000.00")


@pytest.mark.django_db
def test_should_hide_inactive_plans_from_the_public_page(api_client):
    plan = PlanPagoFactory(edicion__curso__publicado=True)
    PlanPago.objects.filter(pk=plan.pk).update(activo=False)
    datos = api_client.get(f"/api/v1/publico/ediciones/{plan.edicion.slug}/").json()
    assert all(p["id"] != plan.pk for p in datos.get("planes", []))


@pytest.mark.django_db
def test_should_list_plans_and_cohorts_filtered():
    plan = PlanPagoFactory()
    PlanPagoFactory()
    cliente = _cliente()
    planes = cliente.get(f"{BASE}/planes/?edicion={plan.edicion_id}").json()
    assert [p["id"] for p in planes] == [plan.pk]
    assert cliente.get(f"{BASE}/planes/?edicion=abc").status_code == 400
    ediciones = cliente.get(f"{BASE}/ediciones/?curso={plan.edicion.curso_id}").json()
    assert [e["id"] for e in ediciones] == [plan.edicion_id]


# ── Regresiones de la revisión ────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_lock_prices_even_with_only_a_pending_payment():
    plan = PlanPagoFactory(monto_cuota=Decimal("500000.00"))
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=timezone.now() + timedelta(minutes=30))
    respuesta = _cliente().patch(f"{BASE}/planes/{plan.pk}/", {"monto_cuota": "1.00"}, format="json")
    assert respuesta.status_code == 409


@pytest.mark.django_db
def test_should_not_move_a_plan_to_another_cohort():
    plan = PlanPagoFactory()
    otra = EdicionFactory()
    respuesta = _cliente().patch(f"{BASE}/planes/{plan.pk}/", {"edicion": otra.pk}, format="json")
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "plan_otra_edicion"


@pytest.mark.django_db
def test_should_return_403_on_course_detail_and_update_without_permission():
    curso = CursoFactory()
    cliente = _cliente(con_permiso=False)
    assert cliente.get(f"{BASE}/cursos/{curso.pk}/").status_code == 403
    assert cliente.patch(f"{BASE}/cursos/{curso.pk}/", {"nombre": "x"}, format="json").status_code == 403


@pytest.mark.django_db
def test_should_reject_a_zero_quota():
    edicion = EdicionFactory()
    assert _cliente().patch(f"{BASE}/ediciones/{edicion.pk}/", {"cupo": 0}, format="json").status_code == 400


@pytest.mark.django_db
def test_should_deactivate_a_plan_through_the_api_and_hide_it_from_the_public_page(api_client):
    plan = PlanPagoFactory(edicion__curso__publicado=True)
    assert _cliente().patch(f"{BASE}/planes/{plan.pk}/", {"activo": False}, format="json").status_code == 200
    datos = api_client.get(f"/api/v1/publico/ediciones/{plan.edicion.slug}/").json()
    assert all(p["id"] != plan.pk for p in datos.get("planes", []))


@pytest.mark.django_db(transaction=True)
def test_should_never_enroll_with_the_old_price_while_the_plan_is_being_changed():
    """Edición del precio y una inscripción a la vez: o la inscripción entra con
    el precio nuevo, o el cambio de precio se rechaza porque ya hay inscriptas.
    Nunca un primer pago con el precio viejo en un plan que quedó con el nuevo."""
    import threading

    from django.db import connection

    from cursos import oferta
    from inscripciones.services import crear_inscripcion
    from inscripciones.tests.test_concurrencia import DATOS
    from usuarios.tests.factories import UsuarioFactory

    for _ in range(4):
        plan = PlanPagoFactory(
            monto_cuota=Decimal("100.00"), edicion__inscripcion_abierta=True, edicion__cupo=None,
            edicion__curso__publicado=True,
        )
        alumna = UsuarioFactory()
        barrera = threading.Barrier(2)
        errores = []

        def cambiar_precio():
            try:
                barrera.wait()
                oferta.actualizar_plan(plan, {"monto_cuota": Decimal("200.00")})
            except Exception as error:  # 409 si la inscripción llegó primero
                errores.append(type(error).__name__)
            finally:
                connection.close()

        def inscribirse():
            try:
                barrera.wait()
                crear_inscripcion(
                    alumna=alumna, edicion_id=plan.edicion_id, plan_id=plan.pk,
                    datos=DATOS,
                )
            finally:
                connection.close()

        hilos = [threading.Thread(target=cambiar_precio), threading.Thread(target=inscribirse)]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join()

        plan.refresh_from_db()
        pago = Inscripcion.objects.get(alumna=alumna).pagos.get()
        assert pago.monto == plan.monto_cuota, (pago.monto, plan.monto_cuota, errores)
