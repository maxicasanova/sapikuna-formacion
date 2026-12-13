"""Talleres asincrónicos ("a tu ritmo"): spec docs/specs/talleres-asincronicos.md.

Un taller no es una cohorte: no tiene fechas, cupo ni lista de espera. Lo que
da derecho a verlo es un `Acceso` (dado a mano por la escuela en la entrega 1;
por una compra con Mercado Pago en la entrega 2). El acceso es para siempre,
salvo que la escuela lo quite.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Taller(models.Model):
    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.PROTECT, related_name="talleres")
    nombre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    bajada = models.CharField(max_length=300, blank=True)
    descripcion = models.TextField(blank=True)
    # Los ovillos (🧶 a 🧶🧶🧶🧶) que usa la escuela para la dificultad.
    nivel = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(4)])
    # Conocimientos previos: un aviso en la página, nunca un bloqueo (decisión de la escuela).
    requisitos = models.CharField(max_length=300, blank=True)
    # Id del video de YouTube de presentación (público).
    video_presentacion = models.CharField(max_length=20, blank=True)
    # Vacío: "consultá el precio" (en la entrega 1 todavía no se vende por la plataforma).
    precio = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    moneda = models.CharField(max_length=3, default="ARS", editable=False)
    publicado = models.BooleanField(default=False)
    orden = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["orden", "nombre"]
        constraints = [models.UniqueConstraint(fields=["escuela", "slug"], name="taller_slug_unico_por_escuela")]
        permissions = [("puede_gestionar_talleres", "Puede gestionar talleres asincrónicos, sus clases y packs")]

    def __str__(self):
        return self.nombre


class Leccion(models.Model):
    """Una clase grabada del taller: un video de YouTube "no listado"."""

    taller = models.ForeignKey(Taller, on_delete=models.CASCADE, related_name="lecciones")
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    # Solo el id del video; nunca se muestra en la página pública.
    video = models.CharField(max_length=20)
    duracion_minutos = models.PositiveSmallIntegerField(null=True, blank=True)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "lección"
        verbose_name_plural = "lecciones"

    def __str__(self):
        return self.titulo


class MaterialTaller(models.Model):
    """PDF u otro material del taller (general o de una clase): un link o un
    archivo subido a la plataforma, nunca los dos."""

    taller = models.ForeignKey(Taller, on_delete=models.CASCADE, related_name="materiales")
    leccion = models.ForeignKey(Leccion, on_delete=models.SET_NULL, null=True, blank=True, related_name="materiales")
    titulo = models.CharField(max_length=200)
    url = models.URLField(max_length=500, blank=True)
    archivo = models.OneToOneField(
        "archivos.Archivo", on_delete=models.PROTECT, null=True, blank=True, related_name="material_taller"
    )
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "material de taller"
        verbose_name_plural = "materiales de taller"

    def __str__(self):
        return self.titulo


class Pack(models.Model):
    """Varios talleres a un precio fijo que pone la escuela."""

    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.PROTECT, related_name="packs")
    nombre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    descripcion = models.TextField(blank=True)
    talleres = models.ManyToManyField(Taller, related_name="packs")
    precio = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    moneda = models.CharField(max_length=3, default="ARS", editable=False)
    publicado = models.BooleanField(default=False)
    orden = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["orden", "nombre"]
        constraints = [models.UniqueConstraint(fields=["escuela", "slug"], name="pack_slug_unico_por_escuela")]

    def __str__(self):
        return self.nombre


class Acceso(models.Model):
    class Origen(models.TextChoices):
        MANUAL = "manual", "Dado por la escuela"
        COMPRA = "compra", "Compra"

    alumna = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="accesos_talleres")
    taller = models.ForeignKey(Taller, on_delete=models.PROTECT, related_name="accesos")
    origen = models.CharField(max_length=10, choices=Origen.choices, default=Origen.MANUAL)
    otorgado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    otorgado_en = models.DateTimeField(default=timezone.now)
    nota = models.CharField(max_length=300, blank=True)
    revocado_en = models.DateTimeField(null=True, blank=True)
    revocado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["-otorgado_en"]
        constraints = [
            models.UniqueConstraint(
                fields=["alumna", "taller"], condition=Q(revocado_en__isnull=True), name="un_acceso_vigente_por_taller"
            )
        ]

    def __str__(self):
        return f"{self.alumna} → {self.taller}"

    @property
    def vigente(self):
        return self.revocado_en is None


class Solicitud(models.Model):
    """Pedido de un taller o pack desde la página. En la entrega 1 es el único
    camino (la escuela cobra por fuera y da el acceso a mano); en la entrega 2
    queda para quien elige un país distinto de Argentina."""

    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.CASCADE, related_name="solicitudes_talleres")
    taller = models.ForeignKey(Taller, on_delete=models.SET_NULL, null=True, blank=True, related_name="solicitudes")
    pack = models.ForeignKey(Pack, on_delete=models.SET_NULL, null=True, blank=True, related_name="solicitudes")
    nombre = models.CharField(max_length=150)
    email = models.EmailField()
    pais = models.CharField(max_length=60)
    ciudad = models.CharField(max_length=120, blank=True)
    mensaje = models.TextField(blank=True, max_length=1000)
    alumna = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    atendida_en = models.DateTimeField(null=True, blank=True)
    atendida_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "solicitud de taller"
        verbose_name_plural = "solicitudes de talleres"

    def __str__(self):
        return f"{self.nombre} <{self.email}>: {self.taller or self.pack}"

    @property
    def que_pidio(self):
        if self.taller_id:
            return self.taller.nombre
        if self.pack_id:
            return f"Pack: {self.pack.nombre}"
        return ""
