from rest_framework import serializers


class SolicitudArrepentimientoSerializer(serializers.Serializer):
    escuela = serializers.SlugField()
    nombre = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    documento = serializers.CharField(max_length=30)
    telefono = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    referencia = serializers.CharField(max_length=300)
    motivo = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
