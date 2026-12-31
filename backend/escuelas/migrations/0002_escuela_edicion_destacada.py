import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("escuelas", "0001_initial"),
        ("cursos", "0005_paginacurso"),
    ]

    operations = [
        migrations.AddField(
            model_name="escuela",
            name="edicion_destacada",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name="+", to="cursos.edicion",
            ),
        ),
    ]
