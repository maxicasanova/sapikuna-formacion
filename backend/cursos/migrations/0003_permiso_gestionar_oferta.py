from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("cursos", "0002_edicion_horas_reserva_lugar_ofrecido"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="curso",
            options={
                "ordering": ["nombre"],
                "permissions": [("puede_gestionar_oferta", "Puede gestionar cursos, cohortes y planes de pago")],
            },
        ),
    ]
