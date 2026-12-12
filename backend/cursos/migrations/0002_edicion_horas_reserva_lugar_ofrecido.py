from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("cursos", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="edicion",
            name="horas_reserva_lugar_ofrecido",
            field=models.PositiveIntegerField(default=48),
        ),
    ]
