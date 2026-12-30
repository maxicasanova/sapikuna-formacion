from django.db import models


class Pago(models.Model):
    class Concepto(models.TextChoices):
        PAGO_UNICO = "pago_unico", "Pago único"
        MATRICULA = "matricula", "Matrícula"
        CUOTA = "cuota", "Cuota"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADO = "aprobado", "Aprobado"
        RECHAZADO = "rechazado", "Rechazado"
        VENCIDO = "vencido", "Vencido"
        CANCELADO = "cancelado", "Cancelado"

    class Moneda(models.TextChoices):
        ARS = "ARS", "Pesos argentinos"
        USD = "USD", "Dólares"

    inscripcion = models.ForeignKey("inscripciones.Inscripcion", on_delete=models.PROTECT, related_name="pagos")
    concepto = models.CharField(max_length=20, choices=Concepto.choices)
    numero_cuota = models.PositiveSmallIntegerField(null=True, blank=True)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, choices=Moneda.choices)
    vencimiento = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    # insc-{inscripcion_id}-pago-{id}: se completa al guardar por primera vez.
    external_reference = models.CharField(max_length=100, unique=True, null=True, blank=True)
    mp_preference_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    mp_payment_id = models.CharField(max_length=100, null=True, blank=True)
    # URL de Checkout Pro de la preferencia vigente (se regenera al reintentar).
    mp_checkout_url = models.URLField(max_length=500, blank=True)
    aprobado_en = models.DateTimeField(null=True, blank=True)
    # Lo que Mercado Pago informó como devuelto (o contracargado). El pago sigue
    # "aprobado": qué pasa con la inscripción lo decide la escuela.
    monto_devuelto = models.DecimalField(max_digits=12, decimal_places=2, default=0, db_default=0)
    # Avisos por email de una cuota (idempotencia de la tarea diaria).
    recordatorio_enviado_en = models.DateTimeField(null=True, blank=True)
    aviso_vencida_enviado_en = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            # Red de seguridad contra cuotas duplicadas si un webhook se procesa dos veces.
            models.UniqueConstraint(
                fields=["inscripcion", "numero_cuota"],
                condition=models.Q(concepto="cuota"),
                name="una_cuota_por_numero",
            ),
        ]

    def __str__(self):
        detalle = f"cuota {self.numero_cuota}" if self.concepto == self.Concepto.CUOTA else self.get_concepto_display()
        return f"Pago #{self.pk} · {detalle} · {self.moneda} {self.monto} ({self.get_estado_display()})"

    # external_reference se completa en save(): crear pagos siempre de a uno
    # (nunca bulk_create), o el webhook no va a poder encontrarlos.
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.external_reference:
            self.external_reference = f"insc-{self.inscripcion_id}-pago-{self.pk}"
            Pago.objects.filter(pk=self.pk).update(external_reference=self.external_reference)


class ConfiguracionMercadoPago(models.Model):
    """Credenciales de Mercado Pago de una escuela. Solo se gestionan por Django
    Admin; nunca se exponen por la API."""

    escuela = models.OneToOneField(
        "escuelas.Escuela", on_delete=models.CASCADE, related_name="configuracion_mercadopago"
    )
    public_key = models.CharField(max_length=200, blank=True)
    access_token = models.CharField(max_length=200, blank=True)
    webhook_secret = models.CharField(max_length=200, blank=True)
    notification_url = models.URLField(max_length=300, blank=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "configuración de Mercado Pago"
        verbose_name_plural = "configuraciones de Mercado Pago"

    def __str__(self):
        return f"Mercado Pago · {self.escuela}"

    @property
    def completa(self):
        return bool(self.access_token and self.webhook_secret)
