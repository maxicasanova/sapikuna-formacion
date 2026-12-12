from rest_framework import serializers

from pagos.models import Pago

from .models import Inscripcion


class CrearInscripcionSerializer(serializers.Serializer):
    edicion = serializers.IntegerField()
    plan = serializers.IntegerField()
    documento = serializers.CharField(max_length=30)
    telefono = serializers.CharField(max_length=30)
    pais = serializers.CharField(max_length=60)
    provincia_ciudad = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    experiencia_previa = serializers.ChoiceField(
        choices=Inscripcion.Experiencia.choices, default=Inscripcion.Experiencia.NINGUNA
    )
    como_nos_conocio = serializers.ChoiceField(
        choices=Inscripcion.ComoNosConocio.choices, required=False, allow_blank=True, default=""
    )
    acepta_terminos = serializers.BooleanField()

    def validate_acepta_terminos(self, value):
        if not value:
            raise serializers.ValidationError("Tenés que aceptar los términos de la inscripción.")
        return value


class PagoAlumnaSerializer(serializers.ModelSerializer):
    concepto_display = serializers.CharField(source="get_concepto_display", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Pago
        fields = [
            "id",
            "concepto",
            "concepto_display",
            "numero_cuota",
            "monto",
            "moneda",
            "vencimiento",
            "estado",
            "estado_display",
            "aprobado_en",
            # Número de operación de Mercado Pago de su propio pago (comprobante).
            "mp_payment_id",
        ]


class InscripcionSerializer(serializers.ModelSerializer):
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    edicion = serializers.SerializerMethodField()
    plan = serializers.SerializerMethodField()
    pagos = PagoAlumnaSerializer(many=True, read_only=True)
    checkout_url = serializers.SerializerMethodField()

    class Meta:
        model = Inscripcion
        fields = [
            "id",
            "estado",
            "estado_display",
            "edicion",
            "plan",
            "reserva_vence_en",
            "confirmada_en",
            "pagos",
            "checkout_url",
            "created_at",
        ]

    def get_edicion(self, obj):
        return {
            "id": obj.edicion_id,
            "slug": obj.edicion.slug,
            "nombre": obj.edicion.nombre,
            "curso": obj.edicion.curso.nombre,
            "fecha_inicio": obj.edicion.fecha_inicio,
        }

    def get_plan(self, obj):
        return {"id": obj.plan_id, "nombre": obj.plan.nombre, "moneda": obj.plan.moneda, "tipo": obj.plan.tipo}

    def get_checkout_url(self, obj):
        if obj.estado != Inscripcion.Estado.PENDIENTE_PAGO:
            return None
        pendiente = next((p for p in obj.pagos.all() if p.estado == Pago.Estado.PENDIENTE), None)
        return (pendiente.mp_checkout_url or None) if pendiente else None
