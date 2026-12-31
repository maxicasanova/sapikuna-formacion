from rest_framework import serializers

from .models import Curso, Edicion, PlanPago
from .services import lugares_ocupados


class CursoEscuelaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Curso
        fields = ["id", "nombre", "slug", "bajada", "descripcion", "modalidad", "publicado"]
        read_only_fields = ["id", "slug"]


class EdicionEscuelaSerializer(serializers.ModelSerializer):
    lugares_ocupados = serializers.SerializerMethodField()
    tiene_inscripciones = serializers.SerializerMethodField()
    destacada = serializers.SerializerMethodField()

    class Meta:
        model = Edicion
        fields = [
            "id", "curso", "nombre", "slug", "fecha_inicio", "fecha_fin", "cupo", "inscripcion_abierta",
            "cierre_inscripcion", "lugar_presencial", "link_whatsapp", "minutos_reserva_pago", "horas_reserva_lugar_ofrecido",
            "lugares_ocupados", "tiene_inscripciones", "destacada",
        ]
        read_only_fields = ["id", "lugares_ocupados", "tiene_inscripciones", "destacada"]
        # Sin slug al crear, lo arma el backend (cursos/oferta.py).
        extra_kwargs = {"cupo": {"min_value": 1}, "slug": {"required": False}}

    def get_lugares_ocupados(self, obj):
        return lugares_ocupados(obj)

    def get_destacada(self, obj):
        return obj.curso.escuela.edicion_destacada_id == obj.pk

    def validate_link_whatsapp(self, valor):
        if valor and not valor.startswith("https://"):
            raise serializers.ValidationError("Usá un link que empiece con https://")
        return valor

    def get_tiene_inscripciones(self, obj):
        anotado = getattr(obj, "con_inscripciones", None)
        return anotado if anotado is not None else obj.inscripciones.exists()

    def get_fields(self):
        fields = super().get_fields()
        # La cohorte de un curso no se cambia de curso una vez creada.
        if self.instance is not None and not isinstance(self.instance, list):
            fields["curso"].read_only = True
        return fields


class PlanEscuelaSerializer(serializers.ModelSerializer):
    total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    tiene_inscripciones = serializers.SerializerMethodField()

    class Meta:
        model = PlanPago
        fields = [
            "id", "edicion", "nombre", "descripcion", "moneda", "tipo", "monto_matricula", "monto_cuota",
            "cantidad_cuotas", "fecha_primera_cuota", "dia_vencimiento", "activo", "orden", "total",
            "tiene_inscripciones",
        ]
        read_only_fields = ["id", "total", "tiene_inscripciones"]

    def get_tiene_inscripciones(self, obj):
        anotado = getattr(obj, "con_inscripciones", None)
        return anotado if anotado is not None else obj.inscripciones.exists()
