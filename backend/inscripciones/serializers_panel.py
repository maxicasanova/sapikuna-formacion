from decimal import Decimal

from rest_framework import serializers

from pagos.models import Pago

from .models import Inscripcion


class PagoPanelSerializer(serializers.ModelSerializer):
    concepto_display = serializers.CharField(source="get_concepto_display", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Pago
        fields = [
            "id", "concepto", "concepto_display", "numero_cuota", "monto", "moneda",
            "vencimiento", "estado", "estado_display", "aprobado_en", "mp_payment_id",
            "monto_devuelto",
        ]


class InscripcionPanelSerializer(serializers.ModelSerializer):
    """Vista de la escuela: datos de contacto y del formulario, plan y pagos.
    Nunca expone links de pago ni credenciales."""

    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    alumna = serializers.SerializerMethodField()
    edicion = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    experiencia_previa_display = serializers.CharField(source="get_experiencia_previa_display", read_only=True)
    como_nos_conocio_display = serializers.CharField(source="get_como_nos_conocio_display", read_only=True)
    pagado = serializers.SerializerMethodField()
    pagos = PagoPanelSerializer(many=True, read_only=True)
    cancelada_por = serializers.SerializerMethodField()

    class Meta:
        model = Inscripcion
        fields = [
            "id", "estado", "estado_display", "alumna", "edicion", "plan",
            "documento", "telefono", "pais", "provincia_ciudad",
            "experiencia_previa", "experiencia_previa_display", "como_nos_conocio", "como_nos_conocio_display",
            "reserva_vence_en", "confirmada_en", "cancelada_en", "cancelada_por", "created_at",
            "pagado", "pagos",
        ]

    def get_alumna(self, obj):
        a = obj.alumna
        return {"id": a.pk, "nombre": a.first_name, "apellido": a.last_name, "email": a.email}

    def get_edicion(self, obj):
        return {"id": obj.edicion_id, "nombre": obj.edicion.nombre, "curso": obj.edicion.curso.nombre}

    def get_plan(self, obj):
        return {"id": obj.plan_id, "nombre": obj.plan.nombre, "moneda": obj.plan.moneda}

    def get_pagado(self, obj):
        total = sum((p.monto - p.monto_devuelto for p in obj.pagos.all() if p.estado == Pago.Estado.APROBADO), Decimal("0"))
        return f"{total:.2f}"

    def get_cancelada_por(self, obj):
        return obj.cancelada_por.email if obj.cancelada_por_id else None
