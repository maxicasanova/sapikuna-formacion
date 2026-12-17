from django.db import models


class Escuela(models.Model):
    """Institución que vende formaciones. Hoy hay una sola (Sapikuna), pero
    todo cuelga de acá para poder sumar escuelas sin reescribir."""

    nombre = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    email_contacto = models.EmailField()
    whatsapp = models.CharField(max_length=30, blank=True)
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
