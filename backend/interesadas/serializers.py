from rest_framework import serializers

from .models import Interesada, Residencia


class AnotarseSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    acepta = serializers.BooleanField()
    motivo = serializers.ChoiceField(choices=Interesada.Motivo.choices, default=Interesada.Motivo.APERTURA)
    # Sin residencia, se anota en la lista de la formación.
    residencia = serializers.IntegerField(required=False, allow_null=True, min_value=1)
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


class ResidenciaPublicaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Residencia
        fields = ["id", "nombre", "descripcion", "lugar", "fecha"]


class ResidenciaPanelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Residencia
        fields = ["id", "nombre", "descripcion", "lugar", "fecha", "visible", "orden"]


class InteresadaPanelSerializer(serializers.ModelSerializer):
    residencia_nombre = serializers.CharField(source="residencia.nombre", default=None, read_only=True)

    class Meta:
        model = Interesada
        fields = ["id", "nombre", "email", "motivo", "residencia", "residencia_nombre", "created_at", "avisada_en"]
