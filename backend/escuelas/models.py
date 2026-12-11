from django.db import models


class Escuela(models.Model):
    """Institución que vende formaciones. Hoy hay una sola (Sapikuna), pero
    todo cuelga de acá para poder sumar escuelas sin reescribir."""

    nombre = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    email_contacto = models.EmailField()
    whatsapp = models.CharField(max_length=30, blank=True)
    activa = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
