from django.core.validators import RegexValidator
from django.db import models

USUARIO_INSTAGRAM = RegexValidator(r"^[A-Za-z0-9._]{1,30}\Z", "Escribí solo el usuario, sin @ ni link.")


class Escuela(models.Model):
    """Institución que vende formaciones. Hoy hay una sola (Sapikuna), pero
    todo cuelga de acá para poder sumar escuelas sin reescribir."""

    nombre = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    email_contacto = models.EmailField()
    whatsapp = models.CharField(max_length=30, blank=True)
    # Solo el usuario (sin @): el link se arma en escuelas.datos.link_instagram.
    instagram_formacion = models.CharField(
        max_length=30, blank=True, default="", db_default="", validators=[USUARIO_INSTAGRAM]
    )
    instagram_taller = models.CharField(
        max_length=30, blank=True, default="", db_default="", validators=[USUARIO_INSTAGRAM]
    )
    activa = models.BooleanField(default=True)
    # Cohorte que muestra la página principal. Se elige desde el panel, así una
    # cohorte nueva se publica sin tocar código.
    edicion_destacada = models.ForeignKey(
        "cursos.Edicion", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    # Página "La escuela" (textos y fotos). Siempre pasa por escuelas.pagina.ContenidoEscuelaSerializer.
    # db_default: una fila insertada fuera de Django (scripts, CI) también queda con {}.
    pagina_institucional = models.JSONField(
        default=dict, db_default=models.Value({}, output_field=models.JSONField()), blank=True
    )
    # Paleta y tipografías del sitio (frontend/src/config/temas.js). Se elige en Configuración.
    class Tema(models.TextChoices):
        ORIGINAL = "original", "Original"
        PONCHO = "poncho", "Poncho tucumano"
        TIERRA = "tierra", "Tierra y patrimonio"

    tema = models.CharField(
        max_length=20, choices=Tema.choices, default=Tema.ORIGINAL, db_default=Tema.ORIGINAL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
