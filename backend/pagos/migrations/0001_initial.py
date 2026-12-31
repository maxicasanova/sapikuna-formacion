import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("escuelas", "0001_initial"),
        ("inscripciones", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="ConfiguracionMercadoPago",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_key", models.CharField(blank=True, max_length=200)),
                ("access_token", models.CharField(blank=True, max_length=200)),
                ("webhook_secret", models.CharField(blank=True, max_length=200)),
                ("notification_url", models.URLField(blank=True, max_length=300)),
                ("actualizado_en", models.DateTimeField(auto_now=True)),
                (
                    "escuela",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="configuracion_mercadopago",
                        to="escuelas.escuela",
                    ),
                ),
            ],
            options={
                "verbose_name": "configuración de Mercado Pago",
                "verbose_name_plural": "configuraciones de Mercado Pago",
            },
        ),
        migrations.CreateModel(
            name="Pago",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "concepto",
                    models.CharField(
                        choices=[("pago_unico", "Pago único"), ("matricula", "Matrícula"), ("cuota", "Cuota")],
                        max_length=20,
                    ),
                ),
                ("numero_cuota", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("monto", models.DecimalField(decimal_places=2, max_digits=12)),
                ("moneda", models.CharField(choices=[("ARS", "Pesos argentinos"), ("USD", "Dólares")], max_length=3)),
                ("vencimiento", models.DateField(blank=True, null=True)),
                (
                    "estado",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("aprobado", "Aprobado"),
                            ("rechazado", "Rechazado"),
                            ("vencido", "Vencido"),
                            ("cancelado", "Cancelado"),
                        ],
                        default="pendiente",
                        max_length=20,
                    ),
                ),
                ("external_reference", models.CharField(blank=True, max_length=100, null=True, unique=True)),
                ("mp_preference_id", models.CharField(blank=True, max_length=100, null=True, unique=True)),
                ("mp_payment_id", models.CharField(blank=True, max_length=100, null=True)),
                ("aprobado_en", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "inscripcion",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pagos",
                        to="inscripciones.inscripcion",
                    ),
                ),
            ],
            options={
                "ordering": ["id"],
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(("concepto", "cuota")),
                        fields=("inscripcion", "numero_cuota"),
                        name="una_cuota_por_numero",
                    )
                ],
            },
        ),
    ]
