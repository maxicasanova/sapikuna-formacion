"""Avisos por email a la escuela/técnico cuando algo falla en producción.

Usa el mecanismo de Django (ADMINS + AdminEmailHandler), sin dependencias
nuevas. Para no inundar la casilla (por ejemplo, Mercado Pago reintentando el
mismo webhook), el mismo error se avisa como mucho una vez cada 15 minutos.
"""
import hashlib
import logging
import os
import time

from django.conf import settings
from django.core.cache import cache
from django.core.mail import mail_admins
from django.utils import timezone
from django.utils.log import AdminEmailHandler

logger = logging.getLogger(__name__)

MINUTOS_ENTRE_AVISOS_IGUALES = 15


class AlertaPorEmailHandler(AdminEmailHandler):
    def emit(self, record):
        firma = f"{record.name}:{record.levelno}:{record.pathname}:{record.lineno}:{record.getMessage()[:200]}"
        clave = "alerta:" + hashlib.sha256(firma.encode()).hexdigest()
        try:
            if not cache.add(clave, 1, timeout=MINUTOS_ENTRE_AVISOS_IGUALES * 60):
                return  # ya se avisó este mismo error hace poco
        except Exception:
            pass  # sin cache (Redis caído) se avisa igual: mejor de más que de menos
        super().emit(record)


# ── Estado de los backups (los revisa una tarea diaria del worker) ─────────────

HORAS_MAXIMAS_SIN_BACKUP = 26
HORAS_MAXIMAS_SIN_COPIA_DRIVE = 13


def _antiguedad_horas(ruta):
    return (time.time() - os.path.getmtime(ruta)) / 3600


def problemas_de_backups():
    """Lista de problemas (texto) con los backups locales y la copia a Drive.
    Vacía si está todo bien."""
    problemas = []
    directorio = settings.BACKUPS_DIR
    if not os.path.isdir(directorio):
        return [f"No se encuentra la carpeta de backups ({directorio}): ¿está corriendo el servicio backup?"]

    dumps = [os.path.join(directorio, n) for n in os.listdir(directorio) if n.endswith(".dump")]
    if not dumps:
        problemas.append("No hay ningún backup de la base.")
    else:
        horas = _antiguedad_horas(max(dumps, key=os.path.getmtime))
        if horas > HORAS_MAXIMAS_SIN_BACKUP:
            problemas.append(f"El último backup de la base tiene {horas:.0f} horas (debería ser diario).")

    estado = os.path.join(os.path.dirname(directorio), "estado", "drive.txt")
    if not os.path.exists(estado):
        problemas.append("La copia a Google Drive nunca informó su estado (¿está corriendo el servicio backup-drive?).")
    else:
        with open(estado, encoding="utf-8") as archivo:
            texto = archivo.read().strip()
        if texto.startswith("SIN_CONFIGURAR"):
            problemas.append("La copia a Google Drive no está configurada (ver docs/backups.md).")
        elif texto.startswith("ERROR"):
            problemas.append(f"La última copia a Google Drive falló: {texto}")
        elif _antiguedad_horas(estado) > HORAS_MAXIMAS_SIN_COPIA_DRIVE:
            problemas.append(
                f"La última copia a Google Drive que salió bien tiene {_antiguedad_horas(estado):.0f} horas."
            )
    return problemas


def avisar_problemas_de_backups():
    problemas = problemas_de_backups()
    if problemas:
        mail_admins(
            "Problema con los backups",
            "Revisá los backups (docs/backups.md):\n\n- " + "\n- ".join(problemas)
            + f"\n\n(Chequeo automático del {timezone.localtime():%d/%m/%Y %H:%M}.)",
        )
    return problemas
