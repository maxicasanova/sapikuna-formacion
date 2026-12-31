import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("escuelas", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="SolicitudArrepentimiento",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("codigo", models.CharField(blank=True, max_length=30, null=True, unique=True)),
                ("nombre", models.CharField(max_length=200)),
                ("email", models.EmailField(max_length=254)),
                ("documento", models.CharField(max_length=30)),
                ("telefono", models.CharField(blank=True, max_length=30)),
                ("referencia", models.CharField(help_text="Qué contrató: formación, cohorte o número de inscripción.", max_length=300)),
                ("motivo", models.TextField(blank=True)),
                ("atendida", models.BooleanField(default=False)),
                ("notas_escuela", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("escuela", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="arrepentimientos", to="escuelas.escuela")),
                ("usuario", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="arrepentimientos", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "solicitud de arrepentimiento",
                "verbose_name_plural": "solicitudes de arrepentimiento",
                "ordering": ["-created_at"],
            },
        ),
    ]
