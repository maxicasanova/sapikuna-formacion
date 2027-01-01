"""Actividades de los módulos y lo que entregan las alumnas.
Spec: docs/specs/actividades-y-notificaciones.md."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Actividad(models.Model):
    modulo = models.ForeignKey("campus.Modulo", on_delete=models.CASCADE, related_name="actividades")
    titulo = models.CharField(max_length=200)
    consigna = models.TextField(max_length=5000)
    # Vale hasta el final de ese día, hora de Argentina. No impide entregar después.
    fecha_limite = models.DateField(null=True, blank=True)
    publicada = models.BooleanField(default=True)
    orden = models.PositiveSmallIntegerField(default=0)
    # Cuándo se avisó a las alumnas (una sola vez, cuando ya la pueden ver).
    anunciada_en = models.DateTimeField(null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["modulo__orden", "modulo_id", "orden", "id"]
        verbose_name_plural = "actividades"

    def __str__(self):
        return self.titulo


class Entrega(models.Model):
    class Estado(models.TextChoices):
        ENTREGADA = "entregada", "Entregada"
        APROBADA = "aprobada", "Aprobada"
        REHACER = "rehacer", "Para rehacer"

    # PROTECT: lo que entregó una alumna no se pierde por borrar la actividad o el módulo.
    actividad = models.ForeignKey(Actividad, on_delete=models.PROTECT, related_name="entregas")
    alumna = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="entregas")
    comentario = models.TextField(max_length=3000, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.ENTREGADA)
    # Última versión enviada.
    entregada_en = models.DateTimeField()
    # Última versión anterior a la primera corrección: es la que cuenta para la
    # fecha límite (rehacer algo entregado a tiempo no la vuelve tardía).
    para_termino_en = models.DateTimeField()
    devolucion = models.TextField(max_length=3000, blank=True)
    corregida_en = models.DateTimeField(null=True, blank=True)
    corregida_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    # Ya fue en el resumen diario a la escuela (se vacía con cada versión nueva).
    resumida_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["entregada_en", "id"]
        constraints = [
            models.UniqueConstraint(fields=["actividad", "alumna"], name="una_entrega_por_alumna_y_actividad")
        ]

    def __str__(self):
        return f"{self.alumna} · {self.actividad}"

    @property
    def fuera_de_termino(self):
        limite = self.actividad.fecha_limite
        return bool(limite) and timezone.localdate(self.para_termino_en) > limite


class ArchivoEntrega(models.Model):
    entrega = models.ForeignKey(Entrega, on_delete=models.CASCADE, related_name="archivos")
    archivo = models.OneToOneField("archivos.Archivo", on_delete=models.PROTECT, related_name="de_entrega")
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "archivo de una entrega"
        verbose_name_plural = "archivos de entregas"

    def __str__(self):
        return str(self.archivo)
