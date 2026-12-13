from django.utils import timezone
from rest_framework import serializers

from archivos.models import Archivo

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
    archivo = serializers.PrimaryKeyRelatedField(
        queryset=Archivo.objects.filter(tipo=Archivo.Tipo.MATERIAL), required=False, allow_null=True
    )
    archivo_info = serializers.SerializerMethodField()

    class Meta:
        model = Material
        fields = ["id", "modulo", "titulo", "descripcion", "tipo", "url", "archivo", "archivo_info", "orden"]

    def get_archivo_info(self, obj):
        if not obj.archivo_id:
            return None
        a = obj.archivo
        return {"nombre": a.nombre, "content_type": a.content_type, "tamanio_bytes": a.tamanio_bytes,
                "url": f"/api/v1/escuela/campus/materiales/{obj.id}/archivo/"}

    def validate_url(self, valor):
        return _solo_https(valor) if valor else ""

    def validate_archivo(self, valor):
        if valor is not None:
            otro = Material.objects.filter(archivo=valor)
            if self.instance is not None:
                otro = otro.exclude(pk=self.instance.pk)
            if otro.exists() or hasattr(valor, "material_taller"):
                raise serializers.ValidationError("Ese archivo ya es parte de otro material.")
        return valor

    def validate(self, datos):
        url = datos.get("url", getattr(self.instance, "url", ""))
        archivo = datos.get("archivo", getattr(self.instance, "archivo", None))
        if bool(url) == bool(archivo):
            raise serializers.ValidationError(
                {"url": ["Cargá un link o subí un archivo (uno de los dos)."]}
            )
        return datos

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
    url = serializers.SerializerMethodField()
    es_archivo = serializers.SerializerMethodField()
    tamanio_bytes = serializers.SerializerMethodField()

    class Meta:
        model = Material
        fields = ["id", "titulo", "descripcion", "tipo", "tipo_display", "url", "es_archivo", "tamanio_bytes"]

    def get_url(self, obj):
        # Un archivo subido se descarga por la plataforma (que controla quién lo ve).
        return f"/api/v1/campus/materiales/{obj.id}/archivo/" if obj.archivo_id else obj.url

    def get_es_archivo(self, obj):
        return bool(obj.archivo_id)

    def get_tamanio_bytes(self, obj):
        return obj.archivo.tamanio_bytes if obj.archivo_id else None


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
