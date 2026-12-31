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

from core.exceptions import ErrorDeNegocio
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
    # Nombres y emails fijos: con datos al azar, "rosa" podía aparecer en otro
    # apellido o email (por ejemplo "Rosales") y el test fallaba de a ratos.
    InscripcionFactory(
        plan=plan, estado=Inscripcion.Estado.LISTA_ESPERA,
        alumna__first_name="Ana", alumna__last_name="Pérez", alumna__email="ana.perez@example.com", documento="11111111",
    )
    InscripcionFactory(  # otra edición
        alumna__first_name="Beatriz", alumna__last_name="Gómez", alumna__email="bea.gomez@example.com", documento="22222222",
    )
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
    # 48 horas por defecto: la persona se entera por email.
    assert timedelta(hours=47) < insc.reserva_vence_en - timezone.now() <= timedelta(hours=48)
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
            panel.ofrecer_lugar(insc)
            resultados.append("ok")
        except ErrorDeNegocio as error:
            resultados.append(error.detail.code)
        except Exception as error:  # pragma: no cover - se reporta abajo
            resultados.append(repr(error))
        finally:
            connection.close()

    # El patch se aplica una sola vez en el hilo principal (patchear en paralelo no es seguro).
    with mock.patch("inscripciones.panel.preparar_checkout", return_value=None):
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


@pytest.mark.django_db
def test_should_email_the_student_when_a_pending_enrollment_is_cancelled(django_capture_on_commit_callbacks):
    insc = InscripcionFactory(estado=Inscripcion.Estado.PENDIENTE_PAGO,
                              reserva_vence_en=timezone.now() + timedelta(minutes=30))

    with django_capture_on_commit_callbacks(execute=True):
        panel.cancelar_inscripcion(insc, usuario=_staff())

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.to == [insc.alumna.email]
    assert "dada de baja" in email.subject
    assert "no hace falta que pagues" in email.body


@pytest.mark.django_db
def test_should_tell_the_student_she_left_the_waitlist_when_a_waitlisted_enrollment_is_cancelled(
    django_capture_on_commit_callbacks,
):
    insc = InscripcionFactory(estado=Inscripcion.Estado.LISTA_ESPERA)

    with django_capture_on_commit_callbacks(execute=True):
        panel.cancelar_inscripcion(insc, usuario=_staff())

    assert "lista de espera" in mail.outbox[0].body
    assert "pagues" not in mail.outbox[0].body


@pytest.mark.django_db
def test_should_tell_the_student_the_school_will_contact_her_when_a_confirmed_enrollment_is_cancelled(
    django_capture_on_commit_callbacks,
):
    insc = InscripcionFactory(estado=Inscripcion.Estado.CONFIRMADA)

    with django_capture_on_commit_callbacks(execute=True):
        panel.cancelar_inscripcion(insc, usuario=_staff())

    cuerpo = mail.outbox[0].body
    assert "la escuela se va a comunicar" in cuerpo
    assert "pagues" not in cuerpo and "lista de espera" not in cuerpo
    assert "\n\n\n" not in cuerpo


@pytest.mark.django_db
def test_should_not_leave_blank_gaps_when_an_expired_enrollment_is_cancelled(django_capture_on_commit_callbacks):
    insc = InscripcionFactory(estado=Inscripcion.Estado.VENCIDA)

    with django_capture_on_commit_callbacks(execute=True):
        panel.cancelar_inscripcion(insc, usuario=_staff())

    assert "\n\n\n" not in mail.outbox[0].body


@pytest.mark.django_db
def test_should_not_email_the_student_when_cancelling_twice(django_capture_on_commit_callbacks):
    insc = InscripcionFactory(estado=Inscripcion.Estado.CANCELADA)

    with django_capture_on_commit_callbacks(execute=True), pytest.raises(ErrorDeNegocio):
        panel.cancelar_inscripcion(insc, usuario=_staff())

    assert mail.outbox == []


# ── Regresiones de la revisión ────────────────────────────────────────────────


@pytest.mark.django_db
def test_should_ignore_list_filters_when_acting_on_one_enrollment():
    insc = InscripcionFactory(estado=Inscripcion.Estado.CONFIRMADA)
    cliente = _cliente(VER, GESTIONAR)

    assert cliente.get(f"{URL}{insc.pk}/?estado=lista_espera&edicion=abc").status_code == 200
    respuesta = cliente.post(f"{URL}{insc.pk}/cancelar/?estado=confirmada&edicion=abc")

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "cancelada"


@pytest.mark.django_db
def test_should_return_400_when_edition_param_is_not_a_number():
    cliente = _cliente(VER, EXPORTAR)
    for url in (f"{URL}?edicion=²", f"{URL}resumen/?edicion=abc", f"{URL}exportar/?edicion=1x"):
        respuesta = cliente.get(url)
        assert respuesta.status_code == 400, url
        assert respuesta.json()["code"] == "edicion_invalida"


@pytest.mark.django_db
def test_should_neutralize_formulas_in_the_exported_file():
    plan = PlanPagoFactory()
    InscripcionFactory(plan=plan, alumna__first_name=' =HYPERLINK("http://x")')

    texto = _cliente(VER, EXPORTAR).get(f"{URL}exportar/?edicion={plan.edicion_id}").content.decode("utf-8")

    # La celda tiene comillas, así que el CSV la encierra entre comillas; adentro empieza con el apóstrofo.
    assert ';"\' =HYPERLINK(""http://x"")";' in texto


@pytest.mark.django_db
def test_should_not_create_payment_link_when_enrollment_was_cancelled_meanwhile():
    from pagos.services import preparar_checkout

    insc = InscripcionFactory(estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en=timezone.now())
    pago = crear_pago_inicial(insc)
    panel.cancelar_inscripcion(insc, usuario=_staff())

    with mock.patch("pagos.mercadopago_client.crear_preferencia") as crear:
        assert preparar_checkout(pago) is None  # el objeto en memoria todavía decía "pendiente"
    crear.assert_not_called()


@pytest.mark.django_db
def test_should_warn_school_when_a_cancelled_installment_is_paid(django_capture_on_commit_callbacks):
    from pagos.services import aprobar_pago

    insc = InscripcionFactory(estado=Inscripcion.Estado.CONFIRMADA)
    cuota = Pago.objects.create(inscripcion=insc, concepto=Pago.Concepto.CUOTA, numero_cuota=2,
                                monto=Decimal("10"), moneda="ARS")
    panel.cancelar_inscripcion(insc, usuario=_staff())

    with django_capture_on_commit_callbacks(execute=True):
        resultado = aprobar_pago(cuota, {"transaction_amount": 10.0, "currency_id": "ARS"}, mp_payment_id="9")

    assert "cancelada" in resultado
    assert any("cancelada" in m.subject for m in mail.outbox)
    cuota.refresh_from_db()
    assert cuota.estado == Pago.Estado.APROBADO  # la plata entró: queda registrada


@pytest.mark.django_db
def test_should_offer_place_even_when_enrollment_is_closed():
    insc = InscripcionFactory(estado=Inscripcion.Estado.LISTA_ESPERA, plan__edicion__inscripcion_abierta=False)

    with mock.patch("inscripciones.panel.preparar_checkout", return_value=None):
        respuesta = _cliente(VER, GESTIONAR).post(f"{URL}{insc.pk}/ofrecer_lugar/")

    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "pendiente_pago"


@pytest.mark.django_db
def test_should_use_the_edition_hours_and_expire_the_payment_link_with_them():
    insc = InscripcionFactory(estado=Inscripcion.Estado.LISTA_ESPERA, plan__edicion__horas_reserva_lugar_ofrecido=6)
    from pagos import mercadopago_client
    from pagos.models import ConfiguracionMercadoPago

    ConfiguracionMercadoPago.objects.create(
        escuela=insc.edicion.curso.escuela, public_key="pk", access_token="tok", webhook_secret="s"
    )
    preferencia = {"id": "pref-6", "init_point": "https://mp.test/pref-6"}

    with mock.patch.object(mercadopago_client, "crear_preferencia", return_value=preferencia) as crear:
        panel.ofrecer_lugar(insc)

    insc.refresh_from_db()
    assert timedelta(hours=5) < insc.reserva_vence_en - timezone.now() <= timedelta(hours=6)
    assert crear.call_args.kwargs["expira_en"] == insc.reserva_vence_en
