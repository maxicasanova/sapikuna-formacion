"""Recuperación de contraseña: link con token de un solo uso por email.

Usa el generador de tokens de Django: el token vence (PASSWORD_RESET_TIMEOUT)
y deja de servir apenas cambia la contraseña o el usuario vuelve a iniciar
sesión, así que no hace falta guardar nada en la base.
"""
import logging

from django.conf import settings
from django.contrib.auth import password_validation
from django.core.cache import cache
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email

from . import email_confirmado
from .models import Usuario, UsuarioManager

logger = logging.getLogger(__name__)


LINKS_POR_EMAIL_POR_HORA = 3


def pedir_restablecimiento(email):
    """Lo llama la view siempre igual, exista o no la cuenta: encola la tarea
    y responde. Así ni la respuesta ni el tiempo dicen si la cuenta existe."""
    from .tasks import mandar_link_restablecimiento

    try:
        mandar_link_restablecimiento.delay(UsuarioManager.normalizar_email(email))
    except Exception:
        logger.exception("No se pudo encolar el pedido de restablecimiento de contraseña")


def link_para_elegir_contrasena(usuario):
    """Link de un solo uso para que una cuenta creada por la escuela (sin
    contraseña) elija la suya. Mismo token y misma pantalla que "olvidé mi
    contraseña"; vence a las PASSWORD_RESET_TIMEOUT."""
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    return f"{settings.FRONTEND_URL}/restablecer-contrasena#uid={uid}&token={token}"


def mandar_link(email):
    """Corre en el worker. Si hay una cuenta activa con ese email, le manda el
    link (como mucho 3 por hora por email, para no inundar una casilla).

    También a las cuentas sin contraseña: las que creó la escuela al dar acceso
    a un taller (si venció el link del primer email) y las creadas con Google
    (por si dejan de entrar con Google). El link llega a su propio email. Para
    bloquear una cuenta se la desactiva (is_active=False)."""
    usuario = Usuario.objects.filter(email=email, is_active=True).first()
    if usuario is None:
        return False
    clave = f"restablecer-contrasena:{usuario.pk}"
    cache.add(clave, 0, timeout=60 * 60)
    if cache.incr(clave) > LINKS_POR_EMAIL_POR_HORA:
        logger.warning("Tope de links de restablecimiento alcanzado para el usuario %s", usuario.pk)
        return False
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    contexto = {
        "nombre": usuario.first_name or usuario.email,
        # En el fragmento (#), no en la query: el navegador no lo manda al
        # servidor, así no queda en los logs de nginx ni viaja en el Referer.
        "link": f"{settings.FRONTEND_URL}/restablecer-contrasena#uid={uid}&token={token}",
        "horas": settings.PASSWORD_RESET_TIMEOUT // 3600,
    }
    cuerpo = render_to_string("emails/restablecer_contrasena.txt", contexto)
    enviar_email.delay("Restablecé tu contraseña", cuerpo, [usuario.email])
    return True


def _usuario_del_link(uid, token):
    try:
        usuario = Usuario.objects.select_for_update().get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
    except (Usuario.DoesNotExist, ValueError, TypeError, OverflowError):
        usuario = None
    if usuario is None or not default_token_generator.check_token(usuario, token):
        raise ErrorDeNegocio(
            "El link venció o ya se usó. Pedí uno nuevo.", code="link_invalido", status_code=400
        )
    return usuario


@transaction.atomic
def restablecer(uid, token, password):
    usuario = _usuario_del_link(uid, token)
    password_validation.validate_password(password, user=usuario)
    usuario.set_password(password)
    usuario.save(update_fields=["password"])
    # El link llegó a esa casilla: queda probado que el email es suyo.
    email_confirmado.confirmar(usuario)
    return usuario
