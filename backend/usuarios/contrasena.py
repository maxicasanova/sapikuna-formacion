"""Recuperación de contraseña: link con token de un solo uso por email.

Usa el generador de tokens de Django: el token vence (PASSWORD_RESET_TIMEOUT)
y deja de servir apenas cambia la contraseña o el usuario vuelve a iniciar
sesión, así que no hace falta guardar nada en la base.
"""
import logging

from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email

from .models import Usuario, UsuarioManager

logger = logging.getLogger(__name__)


def pedir_restablecimiento(email):
    """Si hay una cuenta activa con ese email, le manda el link. Nunca dice si
    la cuenta existe (la respuesta de la API es siempre la misma)."""
    usuario = Usuario.objects.filter(email=UsuarioManager.normalizar_email(email), is_active=True).first()
    if usuario is None or not usuario.has_usable_password():
        return
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    contexto = {
        "nombre": usuario.first_name or usuario.email,
        "link": f"{settings.FRONTEND_URL}/restablecer-contrasena?uid={uid}&token={token}",
        "horas": settings.PASSWORD_RESET_TIMEOUT // 3600,
    }
    cuerpo = render_to_string("emails/restablecer_contrasena.txt", contexto)
    try:
        enviar_email.delay("Restablecé tu contraseña", cuerpo, [usuario.email])
    except Exception:
        logger.exception("No se pudo encolar el email de restablecimiento de contraseña")


def _usuario_del_link(uid, token):
    try:
        usuario = Usuario.objects.get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
    except (Usuario.DoesNotExist, ValueError, TypeError, OverflowError):
        usuario = None
    if usuario is None or not default_token_generator.check_token(usuario, token):
        raise ErrorDeNegocio(
            "El link venció o ya se usó. Pedí uno nuevo.", code="link_invalido", status_code=400
        )
    return usuario


def restablecer(uid, token, password):
    usuario = _usuario_del_link(uid, token)
    password_validation.validate_password(password, user=usuario)
    usuario.set_password(password)
    usuario.save(update_fields=["password"])
    return usuario
