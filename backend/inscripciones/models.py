from django.conf import settings
from django.db import models

ESTADOS_ACTIVOS = ["pendiente_pago", "confirmada", "lista_espera"]


class Inscripcion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE_PAGO = "pendiente_pago", "Pago pendiente"
        CONFIRMADA = "confirmada", "Confirmada"
        LISTA_ESPERA = "lista_espera", "Lista de espera"
        VENCIDA = "vencida", "Vencida"
        CANCELADA = "cancelada", "Cancelada"

    class Experiencia(models.TextChoices):
        NINGUNA = "ninguna", "No, empiezo de cero"
        ALGO = "algo", "Sí, algo de práctica"
        MUCHA = "mucha", "Sí, tejo hace años"

    class ComoNosConocio(models.TextChoices):
        INSTAGRAM = "instagram", "Instagram"
        YOUTUBE = "youtube", "YouTube"
        RECOMENDACION = "recomendacion", "Una alumna o conocida"
        OTRO = "otro", "Otro"

    alumna = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="inscripciones")
    edicion = models.ForeignKey("cursos.Edicion", on_delete=models.PROTECT, related_name="inscripciones")
    plan = models.ForeignKey("cursos.PlanPago", on_delete=models.PROTECT, related_name="inscripciones")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE_PAGO)
    reserva_vence_en = models.DateTimeField(null=True, blank=True)
    confirmada_en = models.DateTimeField(null=True, blank=True)
    # Auditoría de la cancelación desde el panel: quién y cuándo.
    cancelada_en = models.DateTimeField(null=True, blank=True)
    cancelada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inscripciones_canceladas",
    )

    documento = models.CharField(max_length=30)
    telefono = models.CharField(max_length=30)
    pais = models.CharField(max_length=60)
    provincia_ciudad = models.CharField(max_length=120, blank=True)
    experiencia_previa = models.CharField(max_length=10, choices=Experiencia.choices, default=Experiencia.NINGUNA)
    como_nos_conocio = models.CharField(max_length=20, choices=ComoNosConocio.choices, blank=True)
    acepto_terminos_en = models.DateTimeField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Una sola inscripción activa por persona y edición. Después de
            # vencida o cancelada se puede volver a inscribir.
            models.UniqueConstraint(
                fields=["alumna", "edicion"],
                condition=models.Q(estado__in=ESTADOS_ACTIVOS),
                name="una_inscripcion_activa_por_edicion",
            ),
        ]
        permissions = [
            ("puede_ver_inscripciones", "Puede ver las inscripciones"),
            ("puede_exportar_inscripciones", "Puede exportar las inscripciones"),
            ("puede_gestionar_inscripciones", "Puede gestionar las inscripciones"),
        ]

    def __str__(self):
        return f"{self.alumna} · {self.edicion} ({self.get_estado_display()})"
