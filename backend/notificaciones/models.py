from django.conf import settings
from django.db import models


class Notificacion(models.Model):
    """Aviso dentro de la plataforma (la campanita). No reemplaza a los emails
    importantes: ver docs/specs/actividades-y-notificaciones.md, sección 4."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notificaciones")
    titulo = models.CharField(max_length=200)
    texto = models.CharField(max_length=300, blank=True)
    # Ruta interna del sitio ("/mi-formacion/7"), nunca un link externo.
    url = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    leida_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "notificación"
        verbose_name_plural = "notificaciones"
        indexes = [models.Index(fields=["usuario", "-id"], name="notif_usuario_reciente")]

    def __str__(self):
        return f"{self.titulo} → {self.usuario_id}"
