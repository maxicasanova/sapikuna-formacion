from cursos.services import monto_primer_pago

from .models import Pago


def crear_pago_inicial(inscripcion):
    """Crea el pago que confirma la inscripción (pago único, matrícula o cuota 1).

    El monto sale del plan guardado, nunca del request.
    """
    concepto, numero_cuota, monto = monto_primer_pago(inscripcion.plan)
    return Pago.objects.create(
        inscripcion=inscripcion,
        concepto=concepto,
        numero_cuota=numero_cuota,
        monto=monto,
        moneda=inscripcion.plan.moneda,
    )


def url_de_pago(pago):
    """URL de Checkout Pro para pagar este pago.

    Bloque 4: crea (o reutiliza) la preferencia de Mercado Pago. Hasta entonces
    devuelve None y el frontend muestra que el pago todavía no está disponible.
    """
    return None
