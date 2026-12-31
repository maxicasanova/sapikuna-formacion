import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("escuelas", "0002_escuela_edicion_destacada"),
        ("cursos", "0005_paginacurso"),
    ]

    operations = [
        migrations.CreateModel(
            name="Interesada",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=150)),
                ("email", models.EmailField(max_length=254)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("avisada_en", models.DateTimeField(blank=True, null=True)),
                (
                    "avisada_para",
                    models.ForeignKey(
                        blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+", to="cursos.edicion",
                    ),
                ),
                (
                    "edicion",
                    models.ForeignKey(
                        blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+", to="cursos.edicion",
                    ),
                ),
                (
                    "escuela",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE, related_name="interesadas", to="escuelas.escuela",
                    ),
                ),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="interesada",
            constraint=models.UniqueConstraint(
                condition=models.Q(("avisada_en__isnull", True)),
                fields=("escuela", "email"),
                name="una_interesada_pendiente_por_email",
            ),
        ),
    ]
