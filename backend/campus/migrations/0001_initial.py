import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("cursos", "0004_edicion_link_whatsapp"),
    ]

    operations = [
        migrations.CreateModel(
            name="Modulo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titulo", models.CharField(max_length=200)),
                ("descripcion", models.TextField(blank=True)),
                ("orden", models.PositiveSmallIntegerField(default=0)),
                ("disponible_desde", models.DateField(blank=True, null=True)),
                ("edicion", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="modulos", to="cursos.edicion")),
            ],
            options={
                "ordering": ["orden", "id"],
                "permissions": [("puede_gestionar_campus", "Puede gestionar clases, módulos y material de las cohortes")],
            },
        ),
        migrations.CreateModel(
            name="Material",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titulo", models.CharField(max_length=200)),
                ("descripcion", models.CharField(blank=True, max_length=300)),
                ("tipo", models.CharField(choices=[("lectura", "Lectura"), ("video", "Video"), ("archivo", "Archivo"), ("link", "Link")], default="lectura", max_length=10)),
                ("url", models.URLField(max_length=500)),
                ("orden", models.PositiveSmallIntegerField(default=0)),
                ("modulo", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="materiales", to="campus.modulo")),
            ],
            options={"ordering": ["orden", "id"]},
        ),
        migrations.CreateModel(
            name="Clase",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("tipo", models.CharField(choices=[("presencial", "Encuentro presencial"), ("virtual", "Clase virtual")], max_length=12)),
                ("titulo", models.CharField(max_length=200)),
                ("descripcion", models.TextField(blank=True)),
                ("inicio", models.DateTimeField()),
                ("duracion_minutos", models.PositiveSmallIntegerField(default=120)),
                ("lugar", models.CharField(blank=True, max_length=300)),
                ("link_reunion", models.URLField(blank=True, max_length=500)),
                ("link_grabacion", models.URLField(blank=True, max_length=500)),
                ("cancelada", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("edicion", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="clases", to="cursos.edicion")),
                ("modulo", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="clases", to="campus.modulo")),
            ],
            options={"ordering": ["inicio", "id"]},
        ),
    ]
