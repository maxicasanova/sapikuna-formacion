from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("cursos", "0003_permiso_gestionar_oferta"),
    ]

    operations = [
        migrations.AddField(
            model_name="edicion",
            name="link_whatsapp",
            field=models.URLField(blank=True, max_length=300),
        ),
    ]
