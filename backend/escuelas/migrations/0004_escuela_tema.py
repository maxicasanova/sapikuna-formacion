from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("escuelas", "0003_escuela_pagina_institucional")]

    operations = [
        migrations.AddField(
            model_name="escuela",
            name="tema",
            field=models.CharField(
                choices=[("original", "Original"), ("poncho", "Poncho tucumano"), ("tierra", "Tierra y patrimonio")],
                db_default="original",
                default="original",
                max_length=20,
            ),
        ),
    ]
