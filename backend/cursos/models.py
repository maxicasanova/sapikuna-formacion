from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Curso(models.Model):
    class Modalidad(models.TextChoices):
        VIRTUAL = "virtual", "Virtual"
        HIBRIDA = "hibrida", "Híbrida"
        PRESENCIAL = "presencial", "Presencial"

    escuela = models.ForeignKey("escuelas.Escuela", on_delete=models.PROTECT, related_name="cursos")
    nombre = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    bajada = models.CharField(max_length=300, blank=True)
    descripcion = models.TextField(blank=True)
    modalidad = models.CharField(max_length=20, choices=Modalidad.choices, default=Modalidad.HIBRIDA)
    publicado = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nombre"]
        constraints = [
            models.UniqueConstraint(fields=["escuela", "slug"], name="curso_slug_unico_por_escuela"),
        ]
        permissions = [
            ("puede_gestionar_oferta", "Puede gestionar cursos, cohortes y planes de pago"),
        ]

    def __str__(self):
        return self.nombre


class Edicion(models.Model):
    """Una cohorte concreta de un curso: fechas, cupo y planes de pago propios."""

    curso = models.ForeignKey(Curso, on_delete=models.PROTECT, related_name="ediciones")
    nombre = models.CharField(max_length=150)
    slug = models.SlugField(max_length=200, unique=True)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    # null = sin límite de lugares.
    cupo = models.PositiveIntegerField(null=True, blank=True)
    inscripcion_abierta = models.BooleanField(default=False)
    cierre_inscripcion = models.DateTimeField(null=True, blank=True)
    lugar_presencial = models.CharField(max_length=300, blank=True)
    # Canal de dudas de la cohorte (grupo de WhatsApp). Solo lo ven las
    # inscriptas confirmadas, en "Mi formación".
    link_whatsapp = models.URLField(max_length=300, blank=True)
    # Cuánto tiempo retiene un lugar una inscripción con el pago pendiente.
    minutos_reserva_pago = models.PositiveIntegerField(default=60, validators=[MinValueValidator(1)])
    # Cuando la escuela ofrece un lugar a la lista de espera, la persona se
    # entera por email: necesita más margen que quien está pagando en el momento.
    horas_reserva_lugar_ofrecido = models.PositiveIntegerField(default=48, validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_inicio"]

    def __str__(self):
        return f"{self.curso.nombre} · {self.nombre}"

    def clean(self):
        if self.fecha_inicio and self.fecha_fin and self.fecha_fin < self.fecha_inicio:
            raise ValidationError({"fecha_fin": "La fecha de fin no puede ser anterior a la de inicio."})


class PaginaCurso(models.Model):
    """Textos y fotos de la página pública de un curso, editables por la escuela
    desde el panel. La forma del contenido la valida cursos/pagina.py."""

    curso = models.OneToOneField(Curso, on_delete=models.CASCADE, related_name="pagina")
    contenido = models.JSONField(default=dict, blank=True)
    actualizado_por = models.ForeignKey(
        "usuarios.Usuario", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "página del curso"
        verbose_name_plural = "páginas de cursos"
        permissions = [("puede_editar_pagina", "Puede editar los textos y fotos de la página pública")]

    def __str__(self):
        return f"Página de {self.curso}"


class PlanPago(models.Model):
    class Moneda(models.TextChoices):
        ARS = "ARS", "Pesos argentinos"
        USD = "USD", "Dólares"

    class Tipo(models.TextChoices):
        UNICO = "unico", "Pago único"
        MATRICULA_CUOTAS = "matricula_cuotas", "Matrícula + cuotas"
        CUOTAS = "cuotas", "Cuotas"

    edicion = models.ForeignKey(Edicion, on_delete=models.CASCADE, related_name="planes")
    nombre = models.CharField(max_length=150)
    descripcion = models.CharField(max_length=300, blank=True)
    moneda = models.CharField(max_length=3, choices=Moneda.choices, default=Moneda.ARS)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    # Solo en matrícula + cuotas.
    monto_matricula = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    # En pago único, es el monto total.
    monto_cuota = models.DecimalField(max_digits=12, decimal_places=2)
    cantidad_cuotas = models.PositiveSmallIntegerField(default=1)
    fecha_primera_cuota = models.DateField(null=True, blank=True)
    dia_vencimiento = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(28)]
    )
    activo = models.BooleanField(default=True)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "id"]

    def __str__(self):
        return f"{self.nombre} ({self.moneda})"

    def clean(self):
        errores = {}
        if self.monto_cuota is not None and self.monto_cuota <= 0:
            errores["monto_cuota"] = "El monto tiene que ser mayor a cero."

        if self.tipo == self.Tipo.UNICO:
            if self.cantidad_cuotas != 1:
                errores["cantidad_cuotas"] = "Un pago único tiene una sola cuota."
            if self.monto_matricula is not None:
                errores["monto_matricula"] = "Un pago único no lleva matrícula."
        elif self.tipo == self.Tipo.MATRICULA_CUOTAS:
            if self.monto_matricula is None or self.monto_matricula <= 0:
                errores["monto_matricula"] = "Indicá el monto de la matrícula."
            if self.cantidad_cuotas < 1:
                errores["cantidad_cuotas"] = "Tiene que haber al menos una cuota."
            if self.fecha_primera_cuota is None:
                errores["fecha_primera_cuota"] = "Indicá cuándo vence la primera cuota."
        elif self.tipo == self.Tipo.CUOTAS:
            if self.cantidad_cuotas < 2:
                errores["cantidad_cuotas"] = "Un plan en cuotas tiene al menos dos."
            if self.monto_matricula is not None:
                errores["monto_matricula"] = "Este plan no lleva matrícula; usá el tipo matrícula + cuotas."
            if self.fecha_primera_cuota is None:
                errores["fecha_primera_cuota"] = "Indicá cuándo vence la primera cuota."

        if errores:
            raise ValidationError(errores)

    @property
    def total(self):
        return (self.monto_matricula or Decimal("0")) + self.monto_cuota * self.cantidad_cuotas
