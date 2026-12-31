import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import archivos.models


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="Archivo",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("tipo", models.CharField(choices=[("foto", "Foto de la página"), ("material", "Material de un módulo")], max_length=10)),
                ("archivo", models.FileField(max_length=200, upload_to=archivos.models._ruta)),
                ("nombre", models.CharField(help_text="Nombre original, solo para mostrar y descargar.", max_length=200)),
                ("content_type", models.CharField(max_length=60)),
                ("tamanio_bytes", models.PositiveIntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "subido_por",
                    models.ForeignKey(
                        blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+", to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
