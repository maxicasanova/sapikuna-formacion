from django.db import models
from django.db.models import Q


class Residencia(models.Model):
    """Residencia o especialización que la escuela propone. La gente se anota
    como interesada aunque la fecha esté por confirmar (texto libre)."""

    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.CASCADE, related_name="residencias")
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(max_length=3000, blank=True)
    lugar = models.CharField(max_length=150, blank=True)
    fecha = models.CharField(max_length=150, blank=True)
    visible = models.BooleanField(default=False)
    orden = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["orden", "id"]

    def __str__(self):
        return self.nombre


class Interesada(models.Model):
    """Persona que dejó su email en la página para que le avisen cuando abra
    la inscripción. No es la "lista de espera" (esa es de inscripciones con el
    cupo lleno). Todas reciben una vez el aviso de apertura cuando la escuela toca "Avisar";
    las que pidieron información aceptaron además recibir novedades."""

    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.CASCADE, related_name="interesadas")
    # Cohorte que mostraba la página cuando se anotó (puede no haber ninguna).
    edicion = models.ForeignKey("cursos.Edicion", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    # Null: lista de la formación ("Avisame cuando abra"). Si no, la lista de esa residencia.
    residencia = models.ForeignKey(
        Residencia, on_delete=models.RESTRICT, null=True, blank=True, related_name="interesadas"
    )

    class Motivo(models.TextChoices):
        APERTURA = "apertura", "Avisame cuando abra"
        INFORMACION = "informacion", "Quiero recibir información"

    # Qué botón usó. Las dos reciben el aviso de apertura; "información" además
    # aceptó que la escuela le escriba con novedades (se exporta en la planilla).
    motivo = models.CharField(max_length=20, choices=Motivo.choices, default=Motivo.APERTURA)
    nombre = models.CharField(max_length=150)
    email = models.EmailField()
    created_at = models.DateTimeField(auto_now_add=True)
    avisada_en = models.DateTimeField(null=True, blank=True)
    avisada_para = models.ForeignKey(
        "cursos.Edicion", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Una sola anotación pendiente por email en cada lista (anotarse dos veces no duplica el aviso).
            models.UniqueConstraint(
                fields=["escuela", "email"],
                condition=Q(avisada_en__isnull=True, residencia__isnull=True),
                name="una_interesada_pendiente_por_email",
            ),
            models.UniqueConstraint(
                fields=["residencia", "email"],
                condition=Q(avisada_en__isnull=True, residencia__isnull=False),
                name="una_interesada_pendiente_por_residencia",
            ),
        ]

    def __str__(self):
        return f"{self.nombre} <{self.email}>"
