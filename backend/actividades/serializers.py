from rest_framework import serializers

from .models import Actividad, Entrega
from .services import MAXIMO_ARCHIVOS, nombre_de


def _archivos(entrega, base):
    return [
        {
            "id": str(a.archivo_id),
            "nombre": a.archivo.nombre,
            "content_type": a.archivo.content_type,
            "tamanio_bytes": a.archivo.tamanio_bytes,
            "url": f"{base}{a.archivo_id}/",
        }
        for a in entrega.archivos.all()
    ]


class ActividadEscuelaSerializer(serializers.ModelSerializer):
    modulo_titulo = serializers.CharField(source="modulo.titulo", read_only=True)
    total_entregas = serializers.IntegerField(read_only=True, default=0)
    por_corregir = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Actividad
        fields = [
            "id", "modulo", "modulo_titulo", "titulo", "consigna", "fecha_limite", "publicada", "orden",
            "total_entregas", "por_corregir",
        ]

    def validate_titulo(self, valor):
        return " ".join(valor.split())  # va en el asunto de un email: un solo renglón

    def validate_modulo(self, valor):
        if self.instance is not None and valor.edicion_id != self.instance.modulo.edicion_id:
            raise serializers.ValidationError("La actividad no se puede pasar a un módulo de otra cohorte.")
        return valor


class EntregaEscuelaSerializer(serializers.ModelSerializer):
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    alumna = serializers.SerializerMethodField()
    fuera_de_termino = serializers.BooleanField(read_only=True)
    archivos = serializers.SerializerMethodField()

    class Meta:
        model = Entrega
        fields = [
            "id", "alumna", "comentario", "estado", "estado_display", "entregada_en", "fuera_de_termino",
            "devolucion", "corregida_en", "archivos",
        ]

    def get_alumna(self, obj):
        return persona(obj.alumna)

    def get_archivos(self, obj):
        return _archivos(obj, "/api/v1/escuela/entregas/archivos/")


def persona(usuario):
    return {"id": usuario.pk, "nombre": nombre_de(usuario), "email": usuario.email}


class CorregirSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=[Entrega.Estado.APROBADA, Entrega.Estado.REHACER])
    devolucion = serializers.CharField(max_length=3000, allow_blank=True, default="")
    version = serializers.DateTimeField()


class EntregarSerializer(serializers.Serializer):
    comentario = serializers.CharField(max_length=3000, allow_blank=True, default="")
    archivos = serializers.ListField(child=serializers.UUIDField(), max_length=MAXIMO_ARCHIVOS, default=list)


# ── Lo que ve la alumna ───────────────────────────────────────────────────────


def entrega_para_alumna(entrega):
    if entrega is None:
        return None
    return {
        "estado": entrega.estado,
        "estado_display": entrega.get_estado_display(),
        "comentario": entrega.comentario,
        "entregada_en": entrega.entregada_en,
        "fuera_de_termino": entrega.fuera_de_termino,
        "devolucion": entrega.devolucion,
        "corregida_en": entrega.corregida_en,
        "archivos": _archivos(entrega, "/api/v1/actividades/archivos/"),
    }


def actividad_para_alumna(actividad, entrega):
    return {
        "id": actividad.pk,
        "titulo": actividad.titulo,
        "consigna": actividad.consigna,
        "modulo": actividad.modulo.titulo,
        "fecha_limite": actividad.fecha_limite,
        "entrega": entrega_para_alumna(entrega),
    }
