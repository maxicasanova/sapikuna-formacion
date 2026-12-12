from django.utils import timezone
from rest_framework import serializers

from .models import Clase, Material, Modulo


def _solo_https(valor):
    if valor and not valor.startswith("https://"):
        raise serializers.ValidationError("Usá un link que empiece con https://")
    return valor


class ModuloEscuelaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Modulo
        fields = ["id", "edicion", "titulo", "descripcion", "orden", "disponible_desde"]

    def validate_edicion(self, valor):
        if self.instance is not None and valor != self.instance.edicion:
            raise serializers.ValidationError("Un módulo no se puede mover a otra cohorte.")
        return valor


class MaterialEscuelaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = ["id", "modulo", "titulo", "descripcion", "tipo", "url", "orden"]

    def validate_url(self, valor):
        return _solo_https(valor)

    def validate_modulo(self, valor):
        if self.instance is not None and valor.edicion_id != self.instance.modulo.edicion_id:
            raise serializers.ValidationError("El material no se puede pasar a un módulo de otra cohorte.")
        return valor


class EdicionCampusSerializer(serializers.Serializer):
    """Cohortes para elegir en el panel de clases y material."""

    id = serializers.IntegerField()
    nombre = serializers.CharField()
    curso = serializers.CharField(source="curso.nombre")
    fecha_inicio = serializers.DateField()
    fecha_fin = serializers.DateField()


class ClaseEscuelaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clase
        fields = [
            "id", "edicion", "modulo", "tipo", "titulo", "descripcion", "inicio", "duracion_minutos",
            "lugar", "link_reunion", "link_grabacion", "cancelada",
        ]

    def validate_inicio(self, valor):
        # El panel trabaja al minuto: sin segundos, un guardado sin cambios no avisa.
        return valor.replace(second=0, microsecond=0)

    validate_link_reunion = staticmethod(_solo_https)
    validate_link_grabacion = staticmethod(_solo_https)


# ── Lo que ve la alumna ───────────────────────────────────────────────────────


class MaterialAlumnaSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = Material
        fields = ["id", "titulo", "descripcion", "tipo", "tipo_display", "url"]


class ClaseAlumnaSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    modulo = serializers.CharField(source="modulo.titulo", default=None, read_only=True)

    class Meta:
        model = Clase
        fields = [
            "id", "tipo", "tipo_display", "titulo", "descripcion", "inicio", "duracion_minutos", "lugar",
            "link_reunion", "link_grabacion", "cancelada", "modulo",
        ]

    def to_representation(self, obj):
        datos = super().to_representation(obj)
        if obj.cancelada:
            datos["link_reunion"] = ""
        return datos


def modulo_para_alumna(modulo, hoy):
    disponible = modulo.disponible_desde is None or modulo.disponible_desde <= hoy
    return {
        "id": modulo.id,
        "titulo": modulo.titulo,
        "descripcion": modulo.descripcion,
        "disponible": disponible,
        "disponible_desde": modulo.disponible_desde,
        # Material de un módulo todavía no habilitado: no viaja (ni sus links).
        "materiales": MaterialAlumnaSerializer(modulo.materiales.all(), many=True).data if disponible else [],
    }
