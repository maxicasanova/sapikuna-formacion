import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("escuelas", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Curso",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=200)),
                ("slug", models.SlugField(max_length=200)),
                ("bajada", models.CharField(blank=True, max_length=300)),
                ("descripcion", models.TextField(blank=True)),
                (
                    "modalidad",
                    models.CharField(
                        choices=[("virtual", "Virtual"), ("hibrida", "Híbrida"), ("presencial", "Presencial")],
                        default="hibrida",
                        max_length=20,
                    ),
                ),
                ("publicado", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "escuela",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, related_name="cursos", to="escuelas.escuela"
                    ),
                ),
            ],
            options={
                "ordering": ["nombre"],
                "constraints": [
                    models.UniqueConstraint(fields=("escuela", "slug"), name="curso_slug_unico_por_escuela")
                ],
            },
        ),
        migrations.CreateModel(
            name="Edicion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=150)),
                ("slug", models.SlugField(max_length=200, unique=True)),
                ("fecha_inicio", models.DateField()),
                ("fecha_fin", models.DateField()),
                ("cupo", models.PositiveIntegerField(blank=True, null=True)),
                ("inscripcion_abierta", models.BooleanField(default=False)),
                ("cierre_inscripcion", models.DateTimeField(blank=True, null=True)),
                ("lugar_presencial", models.CharField(blank=True, max_length=300)),
                ("minutos_reserva_pago", models.PositiveIntegerField(default=60)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "curso",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, related_name="ediciones", to="cursos.curso"
                    ),
                ),
            ],
            options={"ordering": ["-fecha_inicio"]},
        ),
        migrations.CreateModel(
            name="PlanPago",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=150)),
                ("descripcion", models.CharField(blank=True, max_length=300)),
                (
                    "moneda",
                    models.CharField(
                        choices=[("ARS", "Pesos argentinos"), ("USD", "Dólares")], default="ARS", max_length=3
                    ),
                ),
                (
                    "tipo",
                    models.CharField(
                        choices=[
                            ("unico", "Pago único"),
                            ("matricula_cuotas", "Matrícula + cuotas"),
                            ("cuotas", "Cuotas"),
                        ],
                        max_length=20,
                    ),
                ),
                ("monto_matricula", models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ("monto_cuota", models.DecimalField(decimal_places=2, max_digits=12)),
                ("cantidad_cuotas", models.PositiveSmallIntegerField(default=1)),
                ("fecha_primera_cuota", models.DateField(blank=True, null=True)),
                (
                    "dia_vencimiento",
                    models.PositiveSmallIntegerField(
                        default=10,
                        validators=[
                            django.core.validators.MinValueValidator(1),
                            django.core.validators.MaxValueValidator(28),
                        ],
                    ),
                ),
                ("activo", models.BooleanField(default=True)),
                ("orden", models.PositiveSmallIntegerField(default=0)),
                (
                    "edicion",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, related_name="planes", to="cursos.edicion"
                    ),
                ),
            ],
            options={"ordering": ["orden", "id"]},
        ),
    ]
