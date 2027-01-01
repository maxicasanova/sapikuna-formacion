import uuid

from django.db import models
from django.utils import timezone


def _ruta(instancia, _nombre):
    # La ruta nunca usa el nombre que mandó el usuario: tipo/año/mes/uuid.ext.
    fecha = instancia.created_at or timezone.now()
    return f"{instancia.tipo}/{fecha:%Y/%m}/{instancia.id}{instancia.extension}"


class Archivo(models.Model):
    """Archivo subido desde el panel y guardado en el servidor (volumen `media`).

    Nunca se sirve directo desde disco: siempre pasa por una vista que decide
    quién lo puede ver. Las fotos de la página son públicas; el material, solo
    para inscriptas confirmadas de la cohorte; lo que entrega una alumna, solo
    ella y la escuela."""

    class Tipo(models.TextChoices):
        FOTO = "foto", "Foto de la página"
        MATERIAL = "material", "Material de un módulo"
        ENTREGA = "entrega", "Entrega de una alumna"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    archivo = models.FileField(upload_to=_ruta, max_length=200)
    nombre = models.CharField(max_length=200, help_text="Nombre original, solo para mostrar y descargar.")
    content_type = models.CharField(max_length=60)
    tamanio_bytes = models.PositiveIntegerField()
    subido_por = models.ForeignKey(
        "usuarios.Usuario", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    EXTENSIONES = {"image/jpeg": ".jpg", "image/png": ".png", "application/pdf": ".pdf"}

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_tipo_display()}: {self.nombre}"

    @property
    def extension(self):
        return self.EXTENSIONES.get(self.content_type, "")

    @property
    def url_publica(self):
        return f"/api/v1/publico/fotos/{self.id}/" if self.tipo == self.Tipo.FOTO else None
