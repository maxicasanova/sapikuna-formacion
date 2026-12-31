"""Confirmación de que el email de una cuenta es de quien la usa.

Cualquiera puede registrarse con el email de otra persona. Hasta que se confirma,
la contraseña de esa cuenta no prueba nada: cuando el dueño real del email aparece
por un camino confiable (entra con Google, o la escuela le da un taller a ese
email), se quita la contraseña anterior, lo que además cierra sus sesiones.

Se confirma con el link del email de registro, con el de restablecer la contraseña
o entrando con Google cuando Google administra ese email.
"""
import logging

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.db import transaction
from django.template.loader import render_to_string

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email

from .models import EmailConfirmado

logger = logging.getLogger(__name__)

SAL = "usuarios.confirmar-email"
DIAS_DE_VALIDEZ = 7
EMAILS_POR_HORA = 3


def esta_confirmado(usuario):
    return EmailConfirmado.objects.filter(usuario=usuario, email=usuario.email).exists()


def confirmar(usuario):
    EmailConfirmado.objects.update_or_create(usuario=usuario, defaults={"email": usuario.email})


def tiene_acceso_al_panel(usuario):
    # Ojo: a una cuenta del panel no se le quita la contraseña (ni al dar acceso a
    # un taller ni al entrar con Google). Por eso el acceso al panel solo se da a
    # cuentas que creó la escuela o que ya tienen el email confirmado: si alguien
    # se registró solo con el email de otra persona y después le dan permisos,
    # esa contraseña quedaría vigente. Ver docs/puesta-en-marcha.md.
    return usuario.is_staff or usuario.is_superuser or usuario.user_permissions.exists() or usuario.groups.exists()


def quitar_contrasena_sin_confirmar(usuario):
    """Si nadie confirmó el email, la contraseña pudo ponerla otra persona: deja
    de servir. Devuelve True si la quitó. Llamarla con la fila de la cuenta bloqueada."""
    if not usuario.has_usable_password() or esta_confirmado(usuario):
        return False
    usuario.set_unusable_password()
    usuario.save(update_fields=["password"])
    return True


def _encolar(asunto, cuerpo, email):
    def encolar():
        try:
            enviar_email.delay(asunto, cuerpo, [email])
        except Exception:
            logger.exception("No se pudo encolar el email %r", asunto)

    transaction.on_commit(encolar, robust=True)


def mandar_link(usuario):
    """Como mucho EMAILS_POR_HORA por cuenta. False si ya no hace falta o se llegó al tope."""
    if esta_confirmado(usuario):
        return False
    clave = f"confirmar-email:{usuario.pk}"
    cache.add(clave, 0, timeout=60 * 60)
    if cache.incr(clave) > EMAILS_POR_HORA:
        return False
    token = signing.dumps({"id": usuario.pk, "email": usuario.email}, salt=SAL)
    contexto = {
        # Sin el nombre que cargó quien se registró: puede no ser el dueño del email.
        "email": usuario.email,
        # En el fragmento (#): el navegador no lo manda al servidor.
        "link": f"{settings.FRONTEND_URL}/confirmar-email#token={token}",
        "dias": DIAS_DE_VALIDEZ,
    }
    _encolar("Confirmá tu email", render_to_string("emails/confirmar_email.txt", contexto), usuario.email)
    return True


def confirmar_con_token(usuario, token):
    """El link solo sirve con la sesión de esa misma cuenta abierta: si alguien se
    registró con un email ajeno, que el dueño toque el link no le confirma nada."""
    try:
        datos = signing.loads(token, salt=SAL, max_age=DIAS_DE_VALIDEZ * 24 * 60 * 60)
    except signing.BadSignature:  # incluye el vencimiento
        raise ErrorDeNegocio("El link venció o no es válido. Pedí uno nuevo.", code="link_invalido", status_code=400)
    if datos.get("id") != usuario.pk or datos.get("email") != usuario.email:
        raise ErrorDeNegocio("Este link es de otra cuenta.", code="link_de_otra_cuenta", status_code=400)
    confirmar(usuario)


def avisar_contrasena_quitada(usuario):
    contexto = {"email": usuario.email, "link": f"{settings.FRONTEND_URL}/olvide-contrasena"}
    _encolar("Entraste con Google", render_to_string("emails/contrasena_quitada.txt", contexto), usuario.email)
