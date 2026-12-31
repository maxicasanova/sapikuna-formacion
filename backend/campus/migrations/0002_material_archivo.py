import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("campus", "0001_initial"),
        ("archivos", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="material",
            name="url",
            field=models.URLField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name="material",
            name="archivo",
            field=models.OneToOneField(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name="material", to="archivos.archivo",
            ),
        ),
    ]
