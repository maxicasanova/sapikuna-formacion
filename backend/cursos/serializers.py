from django.utils import timezone
from rest_framework import serializers

from .models import Edicion, PlanPago
from .services import hay_lugar


class PlanPublicoSerializer(serializers.ModelSerializer):
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = PlanPago
        fields = [
            "id",
            "nombre",
            "descripcion",
            "moneda",
            "tipo",
            "monto_matricula",
            "monto_cuota",
            "cantidad_cuotas",
            "fecha_primera_cuota",
            "total",
        ]


def inscripcion_abierta_ahora(edicion, ahora=None):
    ahora = ahora or timezone.now()
    if not edicion.inscripcion_abierta:
        return False
    return edicion.cierre_inscripcion is None or edicion.cierre_inscripcion > ahora


class EdicionPublicaSerializer(serializers.ModelSerializer):
    """Datos públicos de una edición. Nunca expone el cupo exacto ni nada de
    otras inscriptas: solo si hay lugar o no."""

    curso = serializers.SerializerMethodField()
    escuela = serializers.SerializerMethodField()
    planes = serializers.SerializerMethodField()
    inscripcion_abierta = serializers.SerializerMethodField()
    hay_lugar = serializers.SerializerMethodField()

    class Meta:
        model = Edicion
        fields = [
            "id",
            "slug",
            "nombre",
            "fecha_inicio",
            "fecha_fin",
            "lugar_presencial",
            "inscripcion_abierta",
            "hay_lugar",
            "curso",
            "escuela",
            "planes",
        ]

    def get_curso(self, obj):
        curso = obj.curso
        return {
            "nombre": curso.nombre,
            "bajada": curso.bajada,
            "descripcion": curso.descripcion,
            "modalidad": curso.modalidad,
        }

    def get_escuela(self, obj):
        escuela = obj.curso.escuela
        return {"nombre": escuela.nombre, "email_contacto": escuela.email_contacto, "whatsapp": escuela.whatsapp}

    def get_planes(self, obj):
        return PlanPublicoSerializer(obj.planes.filter(activo=True), many=True).data

    def get_inscripcion_abierta(self, obj):
        return inscripcion_abierta_ahora(obj)

    def get_hay_lugar(self, obj):
        return hay_lugar(obj)
