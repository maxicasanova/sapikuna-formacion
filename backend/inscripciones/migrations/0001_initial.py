import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("cursos", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Inscripcion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "estado",
                    models.CharField(
                        choices=[
                            ("pendiente_pago", "Pago pendiente"),
                            ("confirmada", "Confirmada"),
                            ("lista_espera", "Lista de espera"),
                            ("vencida", "Vencida"),
                            ("cancelada", "Cancelada"),
                        ],
                        default="pendiente_pago",
                        max_length=20,
                    ),
                ),
                ("reserva_vence_en", models.DateTimeField(blank=True, null=True)),
                ("confirmada_en", models.DateTimeField(blank=True, null=True)),
                ("documento", models.CharField(max_length=30)),
                ("telefono", models.CharField(max_length=30)),
                ("pais", models.CharField(max_length=60)),
                ("provincia_ciudad", models.CharField(blank=True, max_length=120)),
                (
                    "experiencia_previa",
                    models.CharField(
                        choices=[
                            ("ninguna", "No, empiezo de cero"),
                            ("algo", "Sí, algo de práctica"),
                            ("mucha", "Sí, tejo hace años"),
                        ],
                        default="ninguna",
                        max_length=10,
                    ),
                ),
                (
                    "como_nos_conocio",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("instagram", "Instagram"),
                            ("youtube", "YouTube"),
                            ("recomendacion", "Una alumna o conocida"),
                            ("otro", "Otro"),
                        ],
                        max_length=20,
                    ),
                ),
                ("acepto_terminos_en", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "alumna",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="inscripciones",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "edicion",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, related_name="inscripciones", to="cursos.edicion"
                    ),
                ),
                (
                    "plan",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, related_name="inscripciones", to="cursos.planpago"
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
                "permissions": [
                    ("puede_ver_inscripciones", "Puede ver las inscripciones"),
                    ("puede_exportar_inscripciones", "Puede exportar las inscripciones"),
                    ("puede_gestionar_inscripciones", "Puede gestionar las inscripciones"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("estado__in", ["pendiente_pago", "confirmada", "lista_espera"])),
                        fields=("alumna", "edicion"),
                        name="una_inscripcion_activa_por_edicion",
                    )
                ],
            },
        ),
    ]
