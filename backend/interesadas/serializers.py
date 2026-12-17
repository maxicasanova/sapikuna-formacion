from rest_framework import serializers

from .models import Interesada


class AnotarseSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    acepta = serializers.BooleanField()
    motivo = serializers.ChoiceField(choices=Interesada.Motivo.choices, default=Interesada.Motivo.APERTURA)
    # Campo trampa: invisible para una persona; si viene con algo, es un bot.
    sitio_web = serializers.CharField(required=False, allow_blank=True, max_length=200)

    def validate_nombre(self, valor):
        valor = " ".join(valor.split())
        if not valor:
            raise serializers.ValidationError("Contanos tu nombre.")
        return valor

    def validate_acepta(self, valor):
        if not valor:
            raise serializers.ValidationError("Necesitamos tu OK para escribirte.")
        return valor


class InteresadaPanelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interesada
        fields = ["id", "nombre", "email", "motivo", "created_at", "avisada_en"]
