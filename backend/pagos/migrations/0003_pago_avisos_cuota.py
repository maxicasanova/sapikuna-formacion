from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pagos", "0002_pago_mp_checkout_url"),
    ]

    operations = [
        migrations.AddField(
            model_name="pago",
            name="recordatorio_enviado_en",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="pago",
            name="aviso_vencida_enviado_en",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
