"""Datos de contacto de la escuela, editables desde Configuración."""

import re

from rest_framework import serializers

from .models import USUARIO_INSTAGRAM, Escuela


def link_whatsapp(numero):
    """"+54 9 381 555-1234" → "https://wa.me/5493815551234" (o None)."""
    digitos = re.sub(r"\D", "", numero or "")
    return f"https://wa.me/{digitos}" if digitos else None


def link_instagram(usuario):
    return f"https://www.instagram.com/{usuario}/" if usuario else None


_LINK_INSTAGRAM = re.compile(r"^(?:https?://)?(?:www\.|m\.)?instagram\.com/([^/?#]+)/?(?:[?#].*)?$", re.IGNORECASE)


class _UsuarioInstagram(serializers.CharField):
    """Acepta @usuario, usuario o el link del perfil; devuelve solo el usuario."""

    def __init__(self, **kwargs):
        super().__init__(max_length=200, required=False, allow_blank=True, **kwargs)

    def to_internal_value(self, data):
        valor = super().to_internal_value(data).strip()
        link = _LINK_INSTAGRAM.match(valor)
        usuario = (link.group(1) if link else valor).removeprefix("@")
        if usuario and (not USUARIO_INSTAGRAM.regex.match(usuario) or (link and usuario.lower() in {"p", "reel", "reels", "stories", "explore"})):
            raise serializers.ValidationError("Escribí el usuario (por ejemplo @sapikuna) o el link del perfil.")
        return usuario


class DatosEscuelaSerializer(serializers.ModelSerializer):
    instagram_formacion = _UsuarioInstagram()
    instagram_taller = _UsuarioInstagram()
    whatsapp_link = serializers.SerializerMethodField()

    class Meta:
        model = Escuela
        fields = ["nombre", "email_contacto", "whatsapp", "whatsapp_link", "instagram_formacion", "instagram_taller", "tema"]
        read_only_fields = ["nombre", "whatsapp_link"]

    def get_whatsapp_link(self, obj):
        return link_whatsapp(obj.whatsapp)

    def validate_whatsapp(self, valor):
        valor = " ".join((valor or "").split())
        if not valor:
            return ""
        if not re.fullmatch(r"\+[\d\s()-]+", valor):
            raise serializers.ValidationError("Escribilo con el código de país, por ejemplo +54 9 381 555-1234.")
        if not 10 <= len(re.sub(r"\D", "", valor)) <= 15:
            raise serializers.ValidationError("El número no parece completo: +54 9, característica y número.")
        return valor
