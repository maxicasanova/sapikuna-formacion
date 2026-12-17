from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("interesadas", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="interesada",
            name="motivo",
            field=models.CharField(
                choices=[("apertura", "Avisame cuando abra"), ("informacion", "Quiero recibir información")],
                default="apertura",
                max_length=20,
            ),
        ),
    ]
