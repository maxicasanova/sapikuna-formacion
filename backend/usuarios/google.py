"""Iniciar sesión con Google (Google Identity Services).

El navegador recibe de Google un ID token (JWT firmado) y lo manda acá. El
backend verifica la firma con las claves públicas de Google, la audiencia
(nuestro GOOGLE_CLIENT_ID), el emisor y la expiración. Nunca se confía en datos
que mande el navegador por fuera del token.

Cuenta: se identifica por el email (no se guarda nada nuevo en Usuario).
- Si no hay cuenta con ese email, se crea sin contraseña.
- Si ya hay una, se entra a esa misma cuenta cuando Google es quien responde
  por ese email (Gmail o una cuenta de Google Workspace con `hd`).
  Si nadie había confirmado ese email, la contraseña que tuviera la cuenta deja
  de servir: la pudo haber puesto otra persona (ver email_confirmado.py). Salvo
  en las cuentas del panel, que las crea la escuela.
- Si el email es de otro proveedor, Google lo verificó alguna vez pero no lo
  administra (el dominio pudo cambiar de dueño). Solo se entra a cuentas sin
  contraseña y sin acceso al panel (por ejemplo, las que crea la escuela al dar
  acceso a un taller); al resto se le pide entrar con la contraseña.
"""
import logging

import requests
from django.conf import settings
from django.db import IntegrityError, transaction
from google.auth import exceptions as errores_google
from google.auth.transport import requests as transporte_google
from google.oauth2 import id_token

from core.exceptions import ErrorDeNegocio

from . import email_confirmado
from .models import Usuario, UsuarioManager

logger = logging.getLogger(__name__)

DOMINIOS_DE_GOOGLE = {"gmail.com", "googlemail.com"}
# Para bajar las claves públicas de Google: que un Google lento no deje
# trabado un worker (el valor por defecto de google-auth es 120 s).
TIMEOUT_GOOGLE_SEGUNDOS = 5


class _SesionConTimeout(requests.Session):
    def request(self, *args, **kwargs):
        kwargs.setdefault("timeout", TIMEOUT_GOOGLE_SEGUNDOS)
        return super().request(*args, **kwargs)


def _invalido():
    return ErrorDeNegocio(
        "No pudimos confirmar tu cuenta de Google. Probá de nuevo.", code="google_invalido", status_code=400
    )


def habilitado():
    return bool(settings.GOOGLE_CLIENT_ID)


def _verificar(credencial):
    """Datos del ID token ya verificado (firma, audiencia, emisor, vencimiento)."""
    transporte = transporte_google.Request(session=_SesionConTimeout())
    return id_token.verify_oauth2_token(credencial, transporte, settings.GOOGLE_CLIENT_ID)


def _google_responde_por(datos, email):
    return bool(datos.get("hd")) or email.rsplit("@", 1)[-1] in DOMINIOS_DE_GOOGLE


def _puede_entrar_con_google(usuario, datos, email):
    if _google_responde_por(datos, email):
        return True
    return not usuario.has_usable_password() and not email_confirmado.tiene_acceso_al_panel(usuario)


def usuario_desde_google(credencial):
    """Devuelve (usuario, cuenta_nueva) o levanta ErrorDeNegocio."""
    if not habilitado():
        raise ErrorDeNegocio("El ingreso con Google no está habilitado.", code="google_deshabilitado", status_code=404)
    if not isinstance(credencial, str) or not credencial or len(credencial) > 4096:
        raise _invalido()
    try:
        datos = _verificar(credencial)
    except errores_google.TransportError:  # no se pudieron bajar las claves de Google
        logger.exception("No se pudo verificar el ID token de Google")
        raise ErrorDeNegocio(
            "No pudimos comunicarnos con Google. Probá de nuevo en un rato.", code="google_no_disponible",
            status_code=503,
        )
    except (ValueError, errores_google.GoogleAuthError):  # firma, audiencia, emisor o vencimiento
        logger.info("ID token de Google rechazado")
        raise _invalido()

    email = datos.get("email")
    if not email or datos.get("email_verified") is not True:
        raise ErrorDeNegocio(
            "Tu cuenta de Google no tiene el email verificado.", code="google_email_no_verificado", status_code=400
        )
    email = UsuarioManager.normalizar_email(email)

    usuario = Usuario.objects.filter(email=email).first()
    cuenta_nueva = False
    if usuario is None:
        try:
            with transaction.atomic():
                usuario = Usuario.objects.create_user(
                    email=email,
                    first_name=(datos.get("given_name") or "")[:150],
                    last_name=(datos.get("family_name") or "")[:150],
                )
                usuario.set_unusable_password()
                usuario.save(update_fields=["password"])
                cuenta_nueva = True
        except IntegrityError:  # la misma cuenta se creó a la vez (registro u otro login)
            usuario = Usuario.objects.get(email=email)
    if not cuenta_nueva and not _puede_entrar_con_google(usuario, datos, email):
        raise ErrorDeNegocio(
            "Ya tenés una cuenta con ese email. Entrá con tu contraseña.", code="google_usar_contrasena"
        )

    if not usuario.is_active:
        raise ErrorDeNegocio("Esa cuenta está desactivada.", code="cuenta_inactiva", status_code=403)
    if _google_responde_por(datos, email):
        with transaction.atomic():
            # Se relee con lock: dos ingresos a la vez no se pisan la sesión.
            usuario = Usuario.objects.select_for_update().get(pk=usuario.pk)
            # Con las cuentas del panel no (mismo criterio que talleres): las crea la
            # escuela, no alguien que se registró solo, y sin contraseña quedarían
            # afuera de Django Admin, que no ofrece "entrar con Google".
            if not email_confirmado.tiene_acceso_al_panel(usuario) and email_confirmado.quitar_contrasena_sin_confirmar(
                usuario
            ):
                email_confirmado.avisar_contrasena_quitada(usuario)
            email_confirmado.confirmar(usuario)
    return usuario, cuenta_nueva
