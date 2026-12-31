"""Lo que ve una inscripta confirmada en "Mi formación": calendario de clases,
material por módulo (links de Google Drive u otros) y grabaciones. La escuela
lo administra desde el panel; el canal de dudas es el grupo de WhatsApp de la
cohorte (Edicion.link_whatsapp)."""
from django.db import models


class Modulo(models.Model):
    edicion = models.ForeignKey("cursos.Edicion", on_delete=models.CASCADE, related_name="modulos")
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    orden = models.PositiveSmallIntegerField(default=0)
    # Desde cuándo lo ven las alumnas (vacío: siempre).
    disponible_desde = models.DateField(null=True, blank=True)
    # Programa semana a semana: [{"titulo": "Semana 1 · 6 hs", "contenidos": ["…"]}].
    # Es know-how de la escuela: solo lo ven las inscriptas confirmadas (nunca la
    # página pública, que muestra el resumen de los módulos). Lo valida
    # ModuloEscuelaSerializer.
    semanas = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["orden", "id"]
        permissions = [("puede_gestionar_campus", "Puede gestionar clases, módulos y material de las cohortes")]

    def __str__(self):
        return self.titulo


class Material(models.Model):
    class Tipo(models.TextChoices):
        LECTURA = "lectura", "Lectura"
        VIDEO = "video", "Video"
        ARCHIVO = "archivo", "Archivo"
        LINK = "link", "Link"

    modulo = models.ForeignKey(Modulo, on_delete=models.CASCADE, related_name="materiales")
    titulo = models.CharField(max_length=200)
    descripcion = models.CharField(max_length=300, blank=True)
    tipo = models.CharField(max_length=10, choices=Tipo.choices, default=Tipo.LECTURA)
    # Un material es un link (Drive, YouTube…) o un archivo subido a la
    # plataforma, nunca los dos (lo valida MaterialEscuelaSerializer).
    url = models.URLField(max_length=500, blank=True)
    archivo = models.OneToOneField(
        "archivos.Archivo", on_delete=models.PROTECT, null=True, blank=True, related_name="material"
    )
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]

    def __str__(self):
        return self.titulo


class Clase(models.Model):
    class Tipo(models.TextChoices):
        PRESENCIAL = "presencial", "Encuentro presencial"
        VIRTUAL = "virtual", "Clase virtual"

    edicion = models.ForeignKey("cursos.Edicion", on_delete=models.CASCADE, related_name="clases")
    modulo = models.ForeignKey(Modulo, on_delete=models.SET_NULL, null=True, blank=True, related_name="clases")
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    inicio = models.DateTimeField()
    duracion_minutos = models.PositiveSmallIntegerField(default=120)
    lugar = models.CharField(max_length=300, blank=True)
    link_reunion = models.URLField(max_length=500, blank=True)
    link_grabacion = models.URLField(max_length=500, blank=True)
    # Una clase no se borra: se cancela (y se avisa).
    cancelada = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["inicio", "id"]

    def __str__(self):
        return f"{self.titulo} ({self.inicio:%d/%m/%Y})"
