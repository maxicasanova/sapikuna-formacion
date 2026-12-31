from rest_framework import serializers

from archivos.models import Archivo

from .models import Acceso, Leccion, MaterialTaller, Pack, Solicitud, Taller
from core.youtube import id_de_youtube

MENSAJE_VIDEO = "Pegá el link de un video de YouTube (por ejemplo https://youtu.be/…)."


def _validar_video(valor, obligatorio):
    if not valor:
        if obligatorio:
            raise serializers.ValidationError(MENSAJE_VIDEO)
        return ""
    video = id_de_youtube(valor)
    if video is None:
        raise serializers.ValidationError(MENSAJE_VIDEO)
    return video


_CAMPO_MONTO = serializers.DecimalField(max_digits=12, decimal_places=2)


def _monto(valor):
    """Mismo formato que los DecimalField ("35000.00"), también en los campos armados a mano."""
    return None if valor is None else _CAMPO_MONTO.to_representation(valor)


def _duracion_total(taller):
    minutos = [l.duracion_minutos for l in taller.lecciones.all() if l.duracion_minutos]
    return sum(minutos) if minutos else None


# ── Público ───────────────────────────────────────────────────────────────────


class TallerPublicoSerializer(serializers.ModelSerializer):
    """Catálogo: nunca incluye los videos de las clases (solo el de presentación)."""

    cantidad_clases = serializers.SerializerMethodField()
    duracion_total_minutos = serializers.SerializerMethodField()

    class Meta:
        model = Taller
        fields = [
            "id", "nombre", "slug", "bajada", "nivel", "requisitos", "precio", "moneda", "video_presentacion",
            "cantidad_clases", "duracion_total_minutos",
        ]

    def get_cantidad_clases(self, obj):
        return len(obj.lecciones.all())

    def get_duracion_total_minutos(self, obj):
        return _duracion_total(obj)


class TallerPublicoDetalleSerializer(TallerPublicoSerializer):
    clases = serializers.SerializerMethodField()
    packs = serializers.SerializerMethodField()

    class Meta(TallerPublicoSerializer.Meta):
        fields = TallerPublicoSerializer.Meta.fields + ["descripcion", "clases", "packs"]

    def get_clases(self, obj):
        # Títulos y duración: lo justo para saber qué trae, sin los links.
        return [{"titulo": l.titulo, "duracion_minutos": l.duracion_minutos} for l in obj.lecciones.all()]

    def get_packs(self, obj):
        # Igual que PackPublicoView: solo packs con al menos dos talleres publicados.
        return [
            {"nombre": p.nombre, "slug": p.slug, "precio": _monto(p.precio)}
            for p in obj.packs.all()
            if p.publicado and sum(1 for t in p.talleres.all() if t.publicado) >= 2
        ]


class PackPublicoSerializer(serializers.ModelSerializer):
    talleres = serializers.SerializerMethodField()
    precio_por_separado = serializers.SerializerMethodField()

    class Meta:
        model = Pack
        fields = ["id", "nombre", "slug", "descripcion", "precio", "moneda", "talleres", "precio_por_separado"]

    def _talleres(self, obj):
        return [t for t in obj.talleres.all() if t.publicado]

    def get_talleres(self, obj):
        return [
            {"nombre": t.nombre, "slug": t.slug, "nivel": t.nivel, "precio": _monto(t.precio)}
            for t in self._talleres(obj)
        ]

    def get_precio_por_separado(self, obj):
        """Suma de los precios sueltos (calculada acá, nunca en el navegador).
        None si a alguno le falta el precio."""
        precios = [t.precio for t in self._talleres(obj)]
        return _monto(sum(precios)) if precios and all(p is not None for p in precios) else None


class SolicitudPublicaSerializer(serializers.Serializer):
    taller = serializers.SlugField(required=False, allow_blank=True)
    pack = serializers.SlugField(required=False, allow_blank=True)
    nombre = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    pais = serializers.CharField(max_length=60)
    ciudad = serializers.CharField(max_length=120, required=False, allow_blank=True)
    mensaje = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    acepta = serializers.BooleanField()
    # Campo trampa: invisible para una persona; si viene con algo, es un bot.
    sitio_web = serializers.CharField(required=False, allow_blank=True, max_length=200)

    def validate_nombre(self, valor):
        valor = " ".join(valor.split())
        if not valor:
            raise serializers.ValidationError("Contanos tu nombre.")
        return valor

    def validate_pais(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError("Contanos desde qué país.")
        return valor

    def validate_acepta(self, valor):
        if not valor:
            raise serializers.ValidationError("Necesitamos tu OK para escribirte.")
        return valor

    def validate(self, datos):
        escuela = self.context["escuela"]
        taller_slug, pack_slug = datos.pop("taller", ""), datos.pop("pack", "")
        if bool(taller_slug) == bool(pack_slug):
            raise serializers.ValidationError({"taller": ["Elegí un taller o un pack."]})
        if taller_slug:
            datos["taller"] = Taller.objects.filter(escuela=escuela, slug=taller_slug, publicado=True).first()
            if datos["taller"] is None:
                raise serializers.ValidationError({"taller": ["Ese taller no está disponible."]})
        else:
            datos["pack"] = Pack.objects.filter(escuela=escuela, slug=pack_slug, publicado=True).first()
            if datos["pack"] is None:
                raise serializers.ValidationError({"pack": ["Ese pack no está disponible."]})
        datos.pop("acepta")
        return datos


# ── Alumna ────────────────────────────────────────────────────────────────────


class MaterialAlumnaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    es_archivo = serializers.SerializerMethodField()
    tamanio_bytes = serializers.SerializerMethodField()

    class Meta:
        model = MaterialTaller
        fields = ["id", "titulo", "url", "es_archivo", "tamanio_bytes"]

    def get_url(self, obj):
        # Un archivo subido se descarga por la plataforma, que controla quién lo ve.
        return f"/api/v1/talleres/materiales/{obj.id}/archivo/" if obj.archivo_id else obj.url

    def get_es_archivo(self, obj):
        return bool(obj.archivo_id)

    def get_tamanio_bytes(self, obj):
        return obj.archivo.tamanio_bytes if obj.archivo_id else None


class MiTallerSerializer(serializers.ModelSerializer):
    cantidad_clases = serializers.SerializerMethodField()

    class Meta:
        model = Taller
        fields = ["id", "nombre", "slug", "bajada", "nivel", "cantidad_clases"]

    def get_cantidad_clases(self, obj):
        return len(obj.lecciones.all())


def mi_taller_detalle(taller):
    """Lo que ve una alumna con acceso: clases con su video y el material."""
    materiales = list(taller.materiales.select_related("archivo"))
    por_leccion = {}
    for m in materiales:
        por_leccion.setdefault(m.leccion_id, []).append(m)
    escuela = taller.escuela
    return {
        "id": taller.id,
        "nombre": taller.nombre,
        "slug": taller.slug,
        "bajada": taller.bajada,
        "descripcion": taller.descripcion,
        "nivel": taller.nivel,
        "email_consultas": escuela.email_contacto,
        "lecciones": [
            {
                "id": l.id,
                "titulo": l.titulo,
                "descripcion": l.descripcion,
                "video": l.video,
                "duracion_minutos": l.duracion_minutos,
                "materiales": MaterialAlumnaSerializer(por_leccion.get(l.id, []), many=True).data,
            }
            for l in taller.lecciones.all()
        ],
        "materiales": MaterialAlumnaSerializer(por_leccion.get(None, []), many=True).data,
    }


# ── Escuela ───────────────────────────────────────────────────────────────────


class _SlugUnicoPorEscuela:
    def validate_slug(self, valor):
        modelo = self.Meta.model
        otros = modelo.objects.filter(escuela=self.context["escuela"], slug=valor)
        if self.instance is not None:
            otros = otros.exclude(pk=self.instance.pk)
        if otros.exists():
            raise serializers.ValidationError("Ya hay otro con esa dirección. Elegí otra.")
        return valor


class TallerEscuelaSerializer(_SlugUnicoPorEscuela, serializers.ModelSerializer):
    video_presentacion = serializers.CharField(required=False, allow_blank=True, max_length=300)
    cantidad_clases = serializers.SerializerMethodField()
    cantidad_accesos = serializers.SerializerMethodField()

    class Meta:
        model = Taller
        fields = [
            "id", "nombre", "slug", "bajada", "descripcion", "nivel", "requisitos", "video_presentacion",
            "precio", "moneda", "publicado", "orden", "cantidad_clases", "cantidad_accesos",
        ]

    def validate_video_presentacion(self, valor):
        return _validar_video(valor, obligatorio=False)

    def validate_precio(self, valor):
        if valor is not None and valor <= 0:
            raise serializers.ValidationError("El precio tiene que ser mayor que cero (o dejalo vacío).")
        return valor

    def get_cantidad_clases(self, obj):
        # Anotado en TallerEscuelaViewSet.get_queryset (sin N+1); recién creado, se cuenta.
        valor = getattr(obj, "n_clases", None)
        return obj.lecciones.count() if valor is None else valor

    def get_cantidad_accesos(self, obj):
        valor = getattr(obj, "n_accesos", None)
        return obj.accesos.filter(revocado_en__isnull=True).count() if valor is None else valor


class LeccionEscuelaSerializer(serializers.ModelSerializer):
    video = serializers.CharField(max_length=300)

    class Meta:
        model = Leccion
        fields = ["id", "taller", "titulo", "descripcion", "video", "duracion_minutos", "orden"]

    def validate_video(self, valor):
        return _validar_video(valor, obligatorio=True)

    def validate_taller(self, valor):
        if self.instance is not None and valor != self.instance.taller:
            raise serializers.ValidationError("Una clase no se puede pasar a otro taller.")
        return valor


class MaterialTallerEscuelaSerializer(serializers.ModelSerializer):
    archivo = serializers.PrimaryKeyRelatedField(
        queryset=Archivo.objects.filter(tipo=Archivo.Tipo.MATERIAL), required=False, allow_null=True
    )
    archivo_info = serializers.SerializerMethodField()

    class Meta:
        model = MaterialTaller
        fields = ["id", "taller", "leccion", "titulo", "url", "archivo", "archivo_info", "orden"]

    def get_archivo_info(self, obj):
        if not obj.archivo_id:
            return None
        a = obj.archivo
        return {"nombre": a.nombre, "content_type": a.content_type, "tamanio_bytes": a.tamanio_bytes,
                "url": f"/api/v1/escuela/talleres-materiales/{obj.id}/archivo/"}

    def validate_url(self, valor):
        if valor and not valor.startswith("https://"):
            raise serializers.ValidationError("Usá un link que empiece con https://")
        return valor or ""

    def validate_archivo(self, valor):
        if valor is not None:
            otro = MaterialTaller.objects.filter(archivo=valor)
            if self.instance is not None:
                otro = otro.exclude(pk=self.instance.pk)
            if otro.exists() or hasattr(valor, "material"):
                raise serializers.ValidationError("Ese archivo ya es parte de otro material.")
        return valor

    def validate(self, datos):
        taller = datos.get("taller", getattr(self.instance, "taller", None))
        if self.instance is not None and taller != self.instance.taller:
            raise serializers.ValidationError({"taller": ["El material no se puede pasar a otro taller."]})
        leccion = datos.get("leccion", getattr(self.instance, "leccion", None))
        if leccion is not None and leccion.taller_id != taller.pk:
            raise serializers.ValidationError({"leccion": ["Esa clase es de otro taller."]})
        url = datos.get("url", getattr(self.instance, "url", ""))
        archivo = datos.get("archivo", getattr(self.instance, "archivo", None))
        if bool(url) == bool(archivo):
            raise serializers.ValidationError({"url": ["Cargá un link o subí un archivo (uno de los dos)."]})
        return datos


class PackEscuelaSerializer(_SlugUnicoPorEscuela, serializers.ModelSerializer):
    class Meta:
        model = Pack
        fields = ["id", "nombre", "slug", "descripcion", "talleres", "precio", "moneda", "publicado", "orden"]

    def validate_talleres(self, valor):
        if len(set(valor)) < 2:
            raise serializers.ValidationError("Un pack tiene al menos dos talleres.")
        if any(t.escuela_id != self.context["escuela"].pk for t in valor):
            raise serializers.ValidationError("Hay talleres de otra escuela.")
        return valor

    def validate_precio(self, valor):
        if valor is not None and valor <= 0:
            raise serializers.ValidationError("El precio tiene que ser mayor que cero (o dejalo vacío).")
        return valor


class AccesoEscuelaSerializer(serializers.ModelSerializer):
    taller = serializers.SerializerMethodField()
    alumna = serializers.SerializerMethodField()
    origen_display = serializers.CharField(source="get_origen_display", read_only=True)
    otorgado_por = serializers.CharField(source="otorgado_por.email", default=None, read_only=True)
    revocado_por = serializers.CharField(source="revocado_por.email", default=None, read_only=True)

    class Meta:
        model = Acceso
        fields = [
            "id", "taller", "alumna", "origen", "origen_display", "otorgado_en", "otorgado_por", "nota",
            "revocado_en", "revocado_por",
        ]

    def get_taller(self, obj):
        return {"id": obj.taller_id, "nombre": obj.taller.nombre}

    def get_alumna(self, obj):
        a = obj.alumna
        return {"email": a.email, "nombre": a.first_name, "apellido": a.last_name,
                "cuenta_activada": a.has_usable_password()}


class DarAccesoSerializer(serializers.Serializer):
    email = serializers.EmailField()
    nombre = serializers.CharField(max_length=150, required=False, allow_blank=True)
    apellido = serializers.CharField(max_length=150, required=False, allow_blank=True)
    talleres = serializers.PrimaryKeyRelatedField(queryset=Taller.objects.all(), many=True)
    nota = serializers.CharField(max_length=300, required=False, allow_blank=True)
    solicitud = serializers.PrimaryKeyRelatedField(queryset=Solicitud.objects.all(), required=False, allow_null=True)

    def validate_talleres(self, valor):
        if not valor:
            raise serializers.ValidationError("Elegí al menos un taller.")
        return valor


class SolicitudEscuelaSerializer(serializers.ModelSerializer):
    que_pidio = serializers.CharField(read_only=True)
    talleres = serializers.SerializerMethodField()
    atendida_por = serializers.CharField(source="atendida_por.email", default=None, read_only=True)

    class Meta:
        model = Solicitud
        fields = [
            "id", "que_pidio", "talleres", "nombre", "email", "pais", "ciudad", "mensaje", "created_at",
            "atendida_en", "atendida_por",
        ]

    def get_talleres(self, obj):
        """Ids de los talleres que pidió, para precompletar "Dar acceso"."""
        if obj.taller_id:
            return [obj.taller_id]
        if obj.pack_id:
            return [t.pk for t in obj.pack.talleres.all()]
        return []
