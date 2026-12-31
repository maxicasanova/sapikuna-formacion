from django.conf import settings
from django.db import models


class SolicitudArrepentimiento(models.Model):
    """Pedido de revocación hecho con el botón de arrepentimiento (Ley 24.240
    art. 34, CCyC art. 1110, Res. SCI 424/2020). No exige cuenta: la norma
    prohíbe pedir registración. La escuela la gestiona y devuelve por fuera."""

    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.PROTECT, related_name="arrepentimientos")
    # null hasta el primer save: varios NULL no chocan con unique (un "" sí).
    codigo = models.CharField(max_length=30, unique=True, null=True, blank=True)
    nombre = models.CharField(max_length=200)
    email = models.EmailField()
    documento = models.CharField(max_length=30)
    telefono = models.CharField(max_length=30, blank=True)
    referencia = models.CharField(
        max_length=300, help_text="Qué contrató: formación, cohorte o número de inscripción."
    )
    motivo = models.TextField(blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="arrepentimientos"
    )
    atendida = models.BooleanField(default=False)
    notas_escuela = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "solicitud de arrepentimiento"
        verbose_name_plural = "solicitudes de arrepentimiento"

    def __str__(self):
        return f"{self.codigo} · {self.nombre}"

    def save(self, *args, **kwargs):
        from django.db import transaction

        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.codigo:
                # Código de identificación que exige la Res. 424/2020; se informa en
                # el momento (la norma da hasta 24 h) en pantalla y por email.
                self.codigo = f"ARR-{self.created_at:%Y}-{self.pk:06d}"
                super().save(update_fields=["codigo"])
