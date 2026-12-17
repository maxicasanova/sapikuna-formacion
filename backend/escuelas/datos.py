"""Datos de contacto de la escuela, editables desde Configuración."""

import re

from rest_framework import serializers

from .models import Escuela


def link_whatsapp(numero):
    """"+54 9 381 555-1234" → "https://wa.me/5493815551234" (o None)."""
    digitos = re.sub(r"\D", "", numero or "")
    return f"https://wa.me/{digitos}" if digitos else None


class DatosEscuelaSerializer(serializers.ModelSerializer):
    whatsapp_link = serializers.SerializerMethodField()

    class Meta:
        model = Escuela
        fields = ["nombre", "email_contacto", "whatsapp", "whatsapp_link", "tema"]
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
