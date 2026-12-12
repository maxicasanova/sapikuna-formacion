import logging
import os
import time

import pytest
from django.core import mail
from django.core.cache import cache
from django.test import override_settings

from core.alertas import avisar_problemas_de_backups, problemas_de_backups

ALERTAS = [("tecnica", "tecnica@ejemplo.com")]


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()
    yield
    cache.clear()


@override_settings(ADMINS=ALERTAS, DEBUG=False)
def test_should_email_admins_when_the_app_logs_an_error():
    logging.getLogger("pagos.services").error("Pago 7 aprobado por un monto distinto")
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["tecnica@ejemplo.com"]
    assert "monto distinto" in mail.outbox[0].subject


@override_settings(ADMINS=ALERTAS, DEBUG=False)
def test_should_not_repeat_the_same_error_within_fifteen_minutes():
    log = logging.getLogger("pagos.views")
    for _ in range(5):
        log.error("Error consultando el pago notificado a Mercado Pago")
    log.error("Otro error distinto")
    assert len(mail.outbox) == 2


@override_settings(ADMINS=ALERTAS, DEBUG=False)
def test_should_not_email_warnings():
    logging.getLogger("pagos.views").warning("Webhook de Mercado Pago con firma inválida")
    assert mail.outbox == []


@override_settings(ADMINS=[], DEBUG=False)
def test_should_not_email_anything_when_no_admins_are_configured():
    logging.getLogger("pagos.services").error("algo falló")
    assert mail.outbox == []


@override_settings(ADMINS=ALERTAS, DEBUG=False)
@pytest.mark.django_db
def test_should_email_admins_on_500_without_the_session_cookie(client, monkeypatch):
    from cursos import views

    def explota(*args, **kwargs):
        raise RuntimeError("se rompió algo")

    monkeypatch.setattr(views.EdicionPublicaView, "get", explota)
    client.raise_request_exception = False
    client.cookies["sessionid"] = "valor-secreto-de-sesion"
    client.cookies["csrftoken"] = "valor-secreto-csrf"

    respuesta = client.get("/api/v1/publico/ediciones/cualquiera/")

    assert respuesta.status_code == 500
    assert len(mail.outbox) == 1
    cuerpo = mail.outbox[0].body
    assert "se rompió algo" in cuerpo
    assert "valor-secreto-de-sesion" not in cuerpo
    assert "valor-secreto-csrf" not in cuerpo


@override_settings(ADMINS=ALERTAS, DEBUG=False)
def test_should_count_as_the_same_error_when_only_ids_or_recipients_change():
    log = logging.getLogger("inscripciones.emails")
    for destinatario in ("a@ejemplo.com", "b@ejemplo.com", "c@ejemplo.com"):
        log.error("No se pudo encolar el email %r para %s", "asunto", destinatario)
    assert len(mail.outbox) == 1


@override_settings(ADMINS=ALERTAS, DEBUG=False)
def test_should_alert_on_failed_celery_tasks_and_ignore_invalid_hosts():
    logging.getLogger("celery.app.trace").error("Task pagos.tasks.x raised unexpected: ValueError()")
    logging.getLogger("django.security.DisallowedHost").error("Invalid HTTP_HOST header: 'malo.com'")
    assert [m.subject for m in mail.outbox] == ["[Plataforma] ERROR: Task pagos.tasks.x raised unexpected: ValueError()"]


# ── Revisión diaria de los backups ────────────────────────────────────────────


def _preparar(tmp_path, *, horas_dump=None, estado_drive=None, horas_estado=0):
    dumps = tmp_path / "dumps"
    dumps.mkdir()
    if horas_dump is not None:
        archivo = dumps / "plataforma_db-1.dump"
        archivo.write_bytes(b"x")
        antes = time.time() - horas_dump * 3600
        os.utime(archivo, (antes, antes))
    if estado_drive is not None:
        (tmp_path / "estado").mkdir()
        estado = tmp_path / "estado" / "drive.txt"
        estado.write_text(estado_drive)
        antes = time.time() - horas_estado * 3600
        os.utime(estado, (antes, antes))
    return str(dumps)


def test_should_report_nothing_when_backups_and_drive_are_fresh(tmp_path, settings):
    settings.BACKUPS_DIR = _preparar(tmp_path, horas_dump=3, estado_drive="OK 2027-01-01T10:00Z", horas_estado=2)
    assert problemas_de_backups() == []


def test_should_report_an_old_backup(tmp_path, settings):
    settings.BACKUPS_DIR = _preparar(tmp_path, horas_dump=30, estado_drive="OK", horas_estado=1)
    assert any("30 horas" in p for p in problemas_de_backups())


def test_should_report_missing_backups_and_failed_or_unconfigured_drive(tmp_path, settings):
    settings.BACKUPS_DIR = _preparar(tmp_path, estado_drive="ERROR: falló la copia")
    problemas = problemas_de_backups()
    assert any("No hay ningún backup" in p for p in problemas)
    assert any("falló" in p for p in problemas)


def test_should_report_unconfigured_drive(tmp_path, settings):
    settings.BACKUPS_DIR = _preparar(tmp_path, horas_dump=1, estado_drive="SIN_CONFIGURAR")
    assert any("no está configurada" in p for p in problemas_de_backups())


def test_should_report_a_stale_drive_copy(tmp_path, settings):
    settings.BACKUPS_DIR = _preparar(tmp_path, horas_dump=1, estado_drive="OK", horas_estado=20)
    assert any("Google Drive que salió bien tiene 20 horas" in p for p in problemas_de_backups())


@override_settings(ADMINS=ALERTAS)
def test_should_email_admins_only_when_there_are_problems(tmp_path, settings):
    settings.BACKUPS_DIR = _preparar(tmp_path, horas_dump=1, estado_drive="OK")
    assert avisar_problemas_de_backups() == []
    assert mail.outbox == []

    settings.BACKUPS_DIR = str(tmp_path / "no-existe")
    assert avisar_problemas_de_backups()
    assert "Problema con los backups" in mail.outbox[0].subject
