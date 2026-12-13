"""Iniciar sesión con Google (Google Identity Services).

El navegador recibe de Google un ID token (JWT firmado) y lo manda acá. El
backend verifica la firma con las claves públicas de Google, la audiencia
(nuestro GOOGLE_CLIENT_ID), el emisor y la expiración. Nunca se confía en datos
que mande el navegador por fuera del token.

Cuenta: se identifica por el email (no se guarda nada nuevo en Usuario).
- Si no hay cuenta con ese email, se crea sin contraseña.
- Si ya hay una, se entra a esa misma cuenta, siempre que Google sea quien
  responde por ese email (Gmail o una cuenta de Google Workspace con `hd`).
  Si el email es de otro proveedor y la cuenta tiene contraseña, se pide entrar
  con la contraseña: Google verificó ese email alguna vez, pero no lo administra
  (el dominio pudo cambiar de dueño).
"""
import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from google.auth.transport import requests as transporte_google
from google.oauth2 import id_token

from core.exceptions import ErrorDeNegocio

from .models import Usuario, UsuarioManager

logger = logging.getLogger(__name__)

DOMINIOS_DE_GOOGLE = {"gmail.com", "googlemail.com"}

_INVALIDO = ErrorDeNegocio(
    "No pudimos confirmar tu cuenta de Google. Probá de nuevo.", code="google_invalido", status_code=400
)


def habilitado():
    return bool(settings.GOOGLE_CLIENT_ID)


def _verificar(credencial):
    """Datos del ID token ya verificado (firma, audiencia, emisor, vencimiento)."""
    return id_token.verify_oauth2_token(credencial, transporte_google.Request(), settings.GOOGLE_CLIENT_ID)


def _google_responde_por(datos, email):
    return bool(datos.get("hd")) or email.rsplit("@", 1)[-1] in DOMINIOS_DE_GOOGLE


def usuario_desde_google(credencial):
    """Devuelve (usuario, cuenta_nueva) o levanta ErrorDeNegocio."""
    if not habilitado():
        raise ErrorDeNegocio("El ingreso con Google no está habilitado.", code="google_deshabilitado", status_code=404)
    if not isinstance(credencial, str) or not credencial or len(credencial) > 4096:
        raise _INVALIDO
    try:
        datos = _verificar(credencial)
    except ValueError:  # firma, audiencia, emisor o vencimiento inválidos
        logger.info("ID token de Google rechazado")
        raise _INVALIDO
    except Exception:  # no se pudieron bajar las claves de Google
        logger.exception("No se pudo verificar el ID token de Google")
        raise ErrorDeNegocio(
            "No pudimos comunicarnos con Google. Probá de nuevo en un rato.", code="google_no_disponible",
            status_code=503,
        )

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
        except IntegrityError:  # la misma cuenta se creó a la vez
            usuario = Usuario.objects.get(email=email)
    elif usuario.has_usable_password() and not _google_responde_por(datos, email):
        raise ErrorDeNegocio(
            "Ya tenés una cuenta con ese email. Entrá con tu contraseña.", code="google_usar_contrasena"
        )

    if not usuario.is_active:
        raise ErrorDeNegocio("Esa cuenta está desactivada.", code="cuenta_inactiva", status_code=403)
    return usuario, cuenta_nueva
