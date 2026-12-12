import threading
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from escuelas.tests.factories import InscripcionFactory, PlanPagoFactory
from inscripciones import panel
from inscripciones.models import Inscripcion
from pagos.models import Pago
from pagos.services import crear_pago_inicial
from usuarios.tests.factories import UsuarioFactory

URL = "/api/v1/escuela/inscripciones/"


def _staff(*codenames):
    usuario = UsuarioFactory()
    usuario.user_permissions.add(*Permission.objects.filter(codename__in=codenames))
    return usuario


def _cliente(*codenames):
    cliente = APIClient()
    cliente.force_authenticate(user=_staff(*codenames))
    return cliente


VER = "puede_ver_inscripciones"
EXPORTAR = "puede_exportar_inscripciones"
GESTIONAR = "puede_gestionar_inscripciones"


# ── Permisos ──────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_return_403_when_user_has_no_permission(alumna_client):
    insc = InscripcionFactory()
    assert alumna_client.get(URL).status_code == 403
    assert alumna_client.get(f"{URL}{insc.pk}/").status_code == 403
    assert alumna_client.get(f"{URL}resumen/?edicion={insc.edicion_id}").status_code == 403


@pytest.mark.django_db
def test_should_return_403_when_exporting_without_export_permission():
    insc = InscripcionFactory()
    respuesta = _cliente(VER).get(f"{URL}exportar/?edicion={insc.edicion_id}")
    assert respuesta.status_code == 403


@pytest.mark.django_db
def test_should_return_403_when_exporting_with_export_permission_only():
    insc = InscripcionFactory()
    respuesta = _cliente(EXPORTAR).get(f"{URL}exportar/?edicion={insc.edicion_id}")
    assert respuesta.status_code == 403


@pytest.mark.django_db
def test_should_return_403_when_managing_without_manage_permission():
    insc = InscripcionFactory(estado=Inscripcion.Estado.LISTA_ESPERA)
    cliente = _cliente(VER, EXPORTAR)
    assert cliente.post(f"{URL}{insc.pk}/ofrecer_lugar/").status_code == 403
    assert cliente.post(f"{URL}{insc.pk}/cancelar/").status_code == 403
    insc.refresh_from_db()
    assert insc.estado == Inscripcion.Estado.LISTA_ESPERA


@pytest.mark.django_db
def test_should_return_401_or_403_when_anonymous(api_client):
    assert api_client.get(URL).status_code in (401, 403)


# ── Listado y resumen ─────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_filter_by_edition_state_and_search():
    plan = PlanPagoFactory()
    buscada = InscripcionFactory(plan=plan, alumna__first_name="Rosario", documento="27999888")
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA)
    InscripcionFactory()  # otra edición
    cliente = _cliente(VER)

    por_edicion = cliente.get(f"{URL}?edicion={plan.edicion_id}").json()
    assert por_edicion["count"] == 2
    por_estado = cliente.get(f"{URL}?edicion={plan.edicion_id}&estado=lista_espera").json()
    assert por_estado["count"] == 1
    for termino in ("rosa", "27999", buscada.alumna.email.upper()):
        resultados = cliente.get(f"{URL}?search={termino}").json()["results"]
        assert [r["id"] for r in resultados] == [buscada.pk], termino


@pytest.mark.django_db
def test_should_return_400_when_state_filter_is_invalid():
    respuesta = _cliente(VER).get(f"{URL}?estado=inventado")
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "estado_invalido"


@pytest.mark.django_db
def test_should_include_contact_data_and_paid_amount_but_no_payment_link():
    insc = InscripcionFactory(estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=timezone.now())
    pago = crear_pago_inicial(insc)
    Pago.objects.filter(pk=pago.pk).update(mp_checkout_url="https://mp.test/secreto")

    datos = _cliente(VER).get(f"{URL}{insc.pk}/").json()

    assert datos["alumna"]["email"] == insc.alumna.email
    assert datos["documento"] == insc.documento
    assert datos["pagado"] == "0.00"
    assert "mp.test" not in str(datos)


@pytest.mark.django_db
def test_should_summarize_places_and_states_when_asking_for_summary():
    plan = PlanPagoFactory(edicion__cupo=5, monto_cuota=Decimal("1000"))
    confirmada = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    Pago.objects.create(inscripcion=confirmada, concepto=Pago.Concepto.PAGO_UNICO, monto=Decimal("1000"),
                        moneda="ARS", estado=Pago.Estado.APROBADO)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO,
                       reserva_vence_en=timezone.now() + timedelta(minutes=30))
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO,
                       reserva_vence_en=timezone.now() - timedelta(minutes=1))  # vencida sin marcar
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA)

    datos = _cliente(VER).get(f"{URL}resumen/?edicion={plan.edicion_id}").json()

    assert datos["cupo"] == 5
    assert datos["lugares_ocupados"] == 2
    assert datos["confirmadas"] == 1
    assert datos["pendientes"] == 1
    assert datos["lista_espera"] == 1
    assert datos["recaudado"] == [{"moneda": "ARS", "total": "1000.00"}]


@pytest.mark.django_db
def test_should_return_400_when_summary_has_no_edition():
    respuesta = _cliente(VER).get(f"{URL}resumen/")
    assert respuesta.status_code == 400
    assert respuesta.json()["code"] == "edicion_requerida"


# ── Exportación ───────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_export_csv_for_spanish_excel():
    plan = PlanPagoFactory(nombre="Pago único")
    InscripcionFactory(plan=plan, alumna__first_name="Ñandú", alumna__last_name="Pérez")
    InscripcionFactory()  # otra edición: no sale

    respuesta = _cliente(VER, EXPORTAR).get(f"{URL}exportar/?edicion={plan.edicion_id}")

    assert respuesta.status_code == 200
    assert respuesta["Content-Type"].startswith("text/csv")
    assert "attachment" in respuesta["Content-Disposition"]
    texto = respuesta.content.decode("utf-8")
    assert texto.startswith("﻿")
    lineas = texto.lstrip("﻿").strip().split("\r\n")
    assert len(lineas) == 2
    assert lineas[0].startswith("ID;Estado;")
    assert "Ñandú;Pérez" in lineas[1]
    assert "Pago único" in lineas[1]


def test_should_neutralize_formulas_when_a_cell_starts_with_an_operator():
    assert panel._celda_segura("=HYPERLINK(\"x\")") == "'=HYPERLINK(\"x\")"
    assert panel._celda_segura("+5491155556666") == "'+5491155556666"
    assert panel._celda_segura("Rosario") == "Rosario"


# ── Ofrecer lugar ─────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_reserve_place_and_email_link_when_offering_place(django_capture_on_commit_callbacks):
    insc = InscripcionFactory(estado=Inscripcion.Estado.LISTA_ESPERA, plan__edicion__cupo=2)

    with mock.patch("inscripciones.panel.preparar_checkout", return_value="https://mp.test/lugar"):
        with django_capture_on_commit_callbacks(execute=True):
            respuesta = _cliente(VER, GESTIONAR).post(f"{URL}{insc.pk}/ofrecer_lugar/")

    assert respuesta.status_code == 200
    insc.refresh_from_db()
    assert insc.estado == Inscripcion.Estado.PENDIENTE_PAGO
    assert insc.reserva_vence_en > timezone.now()
    assert insc.pagos.get().estado == Pago.Estado.PENDIENTE
    assert "se liberó un lugar" in mail.outbox[0].subject
    assert "https://mp.test/lugar" in mail.outbox[0].body


@pytest.mark.django_db
def test_should_return_409_when_offering_place_and_edition_is_full():
    plan = PlanPagoFactory(edicion__cupo=1)
    InscripcionFactory(plan=plan, estado=Inscripcion.Estado.CONFIRMADA)
    espera = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA)

    respuesta = _cliente(VER, GESTIONAR).post(f"{URL}{espera.pk}/ofrecer_lugar/")

    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "sin_lugar"
    espera.refresh_from_db()
    assert espera.estado == Inscripcion.Estado.LISTA_ESPERA


@pytest.mark.django_db
def test_should_return_409_when_offering_place_to_enrollment_not_in_waiting_list():
    insc = InscripcionFactory(estado=Inscripcion.Estado.CONFIRMADA)
    respuesta = _cliente(VER, GESTIONAR).post(f"{URL}{insc.pk}/ofrecer_lugar/")
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "no_en_lista_espera"


@pytest.mark.django_db(transaction=True)
def test_should_give_the_last_place_only_once_when_offering_it_twice_at_the_same_time():
    plan = PlanPagoFactory(edicion__cupo=1)
    esperas = [InscripcionFactory(plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA) for _ in range(2)]
    barrera = threading.Barrier(2)
    resultados = []

    def ofrecer(insc):
        try:
            barrera.wait()
            with mock.patch("inscripciones.panel.preparar_checkout", return_value=None):
                panel.ofrecer_lugar(insc)
            resultados.append("ok")
        except Exception as error:
            resultados.append(getattr(error, "detail", error).code if hasattr(error, "detail") else repr(error))
        finally:
            connection.close()

    hilos = [threading.Thread(target=ofrecer, args=(e,)) for e in esperas]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert sorted(resultados) == ["ok", "sin_lugar"]
    assert Inscripcion.objects.filter(edicion=plan.edicion, estado=Inscripcion.Estado.PENDIENTE_PAGO).count() == 1


# ── Cancelar ──────────────────────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_cancel_pending_payments_and_keep_approved_ones_when_cancelling():
    insc = InscripcionFactory(estado=Inscripcion.Estado.CONFIRMADA)
    aprobado = Pago.objects.create(inscripcion=insc, concepto=Pago.Concepto.MATRICULA, monto=Decimal("10"),
                                   moneda="ARS", estado=Pago.Estado.APROBADO)
    pendiente = Pago.objects.create(inscripcion=insc, concepto=Pago.Concepto.CUOTA, numero_cuota=1,
                                    monto=Decimal("10"), moneda="ARS")
    cliente = APIClient()
    staff = _staff(VER, GESTIONAR)
    cliente.force_authenticate(user=staff)

    respuesta = cliente.post(f"{URL}{insc.pk}/cancelar/")

    assert respuesta.status_code == 200
    assert respuesta.json()["cancelada_por"] == staff.email
    insc.refresh_from_db()
    aprobado.refresh_from_db()
    pendiente.refresh_from_db()
    assert insc.estado == Inscripcion.Estado.CANCELADA
    assert insc.cancelada_por == staff and insc.cancelada_en is not None
    assert aprobado.estado == Pago.Estado.APROBADO
    assert pendiente.estado == Pago.Estado.CANCELADO


@pytest.mark.django_db
def test_should_return_409_when_cancelling_twice():
    insc = InscripcionFactory(estado=Inscripcion.Estado.CANCELADA)
    respuesta = _cliente(VER, GESTIONAR).post(f"{URL}{insc.pk}/cancelar/")
    assert respuesta.status_code == 409
    assert respuesta.json()["code"] == "ya_cancelada"


@pytest.mark.django_db
def test_should_free_the_place_when_a_pending_enrollment_is_cancelled():
    plan = PlanPagoFactory(edicion__cupo=1)
    insc = InscripcionFactory(plan=plan, estado=Inscripcion.Estado.PENDIENTE_PAGO,
                              reserva_vence_en=timezone.now() + timedelta(minutes=30))
    cliente = _cliente(VER, GESTIONAR)

    cliente.post(f"{URL}{insc.pk}/cancelar/")

    resumen = cliente.get(f"{URL}resumen/?edicion={plan.edicion_id}").json()
    assert resumen["hay_lugar"] is True
