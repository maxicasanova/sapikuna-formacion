import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("cursos", "0004_edicion_link_whatsapp"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PaginaCurso",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("contenido", models.JSONField(blank=True, default=dict)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "actualizado_por",
                    models.ForeignKey(
                        blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+", to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "curso",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE, related_name="pagina", to="cursos.curso"
                    ),
                ),
            ],
            options={
                "verbose_name": "página del curso",
                "verbose_name_plural": "páginas de cursos",
                "permissions": [("puede_editar_pagina", "Puede editar los textos y fotos de la página pública")],
            },
        ),
    ]
