import calendar
import logging
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from cursos.models import Edicion, PlanPago
from cursos.services import hay_lugar, monto_primer_pago

from . import mercadopago_client
from .models import ConfiguracionMercadoPago, Pago

logger = logging.getLogger(__name__)


class WebhookInvalidoError(Exception):
    """La notificación no trae lo necesario o no corresponde a un pago nuestro."""


# ── Creación de pagos ─────────────────────────────────────────────────────────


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


def es_pago_inicial(pago):
    return pago.concepto in (Pago.Concepto.PAGO_UNICO, Pago.Concepto.MATRICULA) or (
        pago.concepto == Pago.Concepto.CUOTA and pago.numero_cuota == 1 and pago.inscripcion.plan.tipo == PlanPago.Tipo.CUOTAS
    )


def _sumar_meses(fecha, meses, dia):
    anio = fecha.year + (fecha.month - 1 + meses) // 12
    mes = (fecha.month - 1 + meses) % 12 + 1
    return date(anio, mes, min(dia, calendar.monthrange(anio, mes)[1]))


def generar_cuotas(inscripcion):
    """Crea las cuotas que faltan como pagos pendientes con vencimiento mensual.

    Idempotente: no duplica una cuota que ya existe (y además el constraint
    una_cuota_por_numero lo impide en la base). Se crean de a una para que
    external_reference se complete en save().
    """
    plan = inscripcion.plan
    if plan.tipo == PlanPago.Tipo.UNICO:
        return []
    primera = 1 if plan.tipo == PlanPago.Tipo.MATRICULA_CUOTAS else 2
    existentes = set(
        inscripcion.pagos.filter(concepto=Pago.Concepto.CUOTA).values_list("numero_cuota", flat=True)
    )
    creadas = []
    for numero in range(primera, plan.cantidad_cuotas + 1):
        if numero in existentes:
            continue
        creadas.append(
            Pago.objects.create(
                inscripcion=inscripcion,
                concepto=Pago.Concepto.CUOTA,
                numero_cuota=numero,
                monto=plan.monto_cuota,
                moneda=plan.moneda,
                vencimiento=_sumar_meses(plan.fecha_primera_cuota, numero - 1, plan.dia_vencimiento),
            )
        )
    return creadas


# ── Checkout Pro ──────────────────────────────────────────────────────────────


def _configuracion_de(inscripcion):
    escuela = inscripcion.edicion.curso.escuela
    return ConfiguracionMercadoPago.objects.filter(escuela=escuela).first()


def _notification_url(configuracion):
    if configuracion.notification_url:
        return configuracion.notification_url
    return f"{settings.BACKEND_PUBLIC_URL}/api/v1/pagos/webhook/mercadopago/{configuracion.escuela.slug}/"


def preparar_checkout(pago):
    """Crea la preferencia de Mercado Pago del pago (si no tiene una vigente) y
    guarda su URL. Devuelve la URL o None si la escuela todavía no configuró
    Mercado Pago o Mercado Pago no respondió (la alumna puede reintentar)."""
    if pago.estado != Pago.Estado.PENDIENTE:
        return None
    if pago.mp_checkout_url:
        return pago.mp_checkout_url

    inscripcion = pago.inscripcion
    configuracion = _configuracion_de(inscripcion)
    if configuracion is None or not configuracion.completa:
        logger.warning("Mercado Pago sin configurar para la escuela de la inscripción %s", inscripcion.pk)
        return None

    titulo = f"{inscripcion.edicion.curso.nombre} · {pago.get_concepto_display()}"
    if pago.concepto == Pago.Concepto.CUOTA:
        titulo += f" {pago.numero_cuota}"
    # El link del primer pago vence con la reserva; las cuotas no vencen.
    expira_en = inscripcion.reserva_vence_en if es_pago_inicial(pago) else None
    intento = pago.updated_at.strftime("%Y%m%d%H%M%S%f")
    try:
        preferencia = mercadopago_client.crear_preferencia(
            configuracion,
            titulo=titulo,
            monto=pago.monto,
            moneda=pago.moneda,
            external_reference=pago.external_reference,
            notification_url=_notification_url(configuracion),
            back_url=f"{settings.FRONTEND_URL}/inscripciones/{inscripcion.pk}/resultado",
            email_pagador=inscripcion.alumna.email,
            expira_en=expira_en,
            idempotency_key=f"{pago.external_reference}-{intento}",
        )
    except mercadopago_client.MercadoPagoError:
        logger.exception("No se pudo crear la preferencia del pago %s", pago.pk)
        return None

    pago.mp_preference_id = preferencia["id"]
    pago.mp_checkout_url = preferencia["init_point"]
    pago.save(update_fields=["mp_preference_id", "mp_checkout_url", "updated_at"])
    return pago.mp_checkout_url


def preparar_reintento(pago):
    """Permite volver a intentar un pago rechazado: lo deja pendiente y sin
    preferencia, para que preparar_checkout cree una nueva."""
    if pago.estado == Pago.Estado.RECHAZADO:
        pago.estado = Pago.Estado.PENDIENTE
    pago.mp_preference_id = None
    pago.mp_checkout_url = ""
    pago.save(update_fields=["estado", "mp_preference_id", "mp_checkout_url", "updated_at"])
    return pago


# ── Webhook ───────────────────────────────────────────────────────────────────


def procesar_webhook(*, escuela_slug, query_params, headers, body):
    """Único punto de entrada del webhook. Valida la firma una sola vez y
    procesa notificaciones de tipo payment. Idempotente: el mismo aviso
    reenviado no cambia nada.

    Lanza FirmaInvalidaError (sin procesar nada) o WebhookInvalidoError.
    Devuelve una descripción corta de lo que hizo (para logs y tests).
    """
    configuracion = ConfiguracionMercadoPago.objects.select_related("escuela").filter(
        escuela__slug=escuela_slug
    ).first()
    if configuracion is None:
        raise WebhookInvalidoError(f"No hay configuración de Mercado Pago para la escuela {escuela_slug!r}.")

    data_id = query_params.get("data.id") or (body.get("data") or {}).get("id")
    if not data_id:
        raise WebhookInvalidoError("La notificación no trae data.id.")

    mercadopago_client.validar_firma_webhook(
        configuracion,
        x_signature=headers.get("x-signature"),
        x_request_id=headers.get("x-request-id"),
        data_id=data_id,
    )

    tipo = (body.get("type") or query_params.get("type") or "").lower()
    if tipo != "payment":
        return f"ignorado: tipo {tipo!r}"

    pago_mp = mercadopago_client.obtener_pago(configuracion, data_id)
    pago = _pago_por_referencia(pago_mp.get("external_reference") or "", configuracion.escuela_id)
    estado_mp = pago_mp.get("status")
    if estado_mp == "approved":
        return aprobar_pago(pago, pago_mp, mp_payment_id=str(data_id))
    if estado_mp in ("rejected", "cancelled"):
        return rechazar_pago(pago, mp_payment_id=str(data_id))
    return f"sin cambios: estado {estado_mp!r}"


def _pago_por_referencia(external_reference, escuela_id):
    pago = (
        Pago.objects.select_related("inscripcion__edicion__curso")
        .filter(external_reference=external_reference)
        .first()
    )
    if pago is None or pago.inscripcion.edicion.curso.escuela_id != escuela_id:
        raise WebhookInvalidoError(f"external_reference no reconocida: {external_reference!r}")
    return pago


def aprobar_pago(pago, pago_mp, *, mp_payment_id):
    """Registra un pago aprobado por Mercado Pago, todo en una sola transacción.

    Nunca se pierde un pago: si la reserva había vencido y ya no hay lugar, la
    inscripción se confirma igual y se avisa a la escuela. Un pago sobre una
    inscripción cancelada se registra como aprobado pero no la reactiva. Los
    avisos salen recién después del commit.
    """
    from inscripciones.models import ESTADOS_ACTIVOS, Inscripcion

    with transaction.atomic():
        pago = Pago.objects.select_for_update().select_related("inscripcion").get(pk=pago.pk)
        if pago.estado == Pago.Estado.APROBADO:
            return "idempotente: ya estaba aprobado"
        inscripcion = pago.inscripcion

        monto_mp = Decimal(str(pago_mp.get("transaction_amount", "0")))
        moneda_mp = pago_mp.get("currency_id")
        if monto_mp != pago.monto or moneda_mp != pago.moneda:
            logger.error(
                "Pago %s aprobado por un monto distinto: esperado %s %s, recibido %s %s",
                pago.pk, pago.moneda, pago.monto, moneda_mp, monto_mp,
            )
            _avisar_despues_del_commit(
                inscripcion,
                "Pago con monto distinto al esperado",
                f"Mercado Pago aprobó {moneda_mp} {monto_mp} para el pago #{pago.pk} "
                f"(esperado {pago.moneda} {pago.monto}). No se confirmó: revisalo en Mercado Pago "
                f"(operación {mp_payment_id}).",
            )
            return "no confirmado: monto distinto"

        ahora = timezone.now()
        pago.estado = Pago.Estado.APROBADO
        pago.mp_payment_id = mp_payment_id
        pago.aprobado_en = ahora
        pago.save(update_fields=["estado", "mp_payment_id", "aprobado_en", "updated_at"])

        if not es_pago_inicial(pago):
            return "cuota aprobada"

        # Mismo orden de locks que crear_inscripcion (edición, después inscripción).
        edicion = Edicion.objects.select_for_update(of=("self",)).get(pk=inscripcion.edicion_id)
        inscripcion = Inscripcion.objects.select_for_update().get(pk=inscripcion.pk)

        if inscripcion.estado == Inscripcion.Estado.CONFIRMADA:
            return "pago inicial aprobado (ya estaba confirmada)"
        if inscripcion.estado == Inscripcion.Estado.CANCELADA:
            _avisar_despues_del_commit(
                inscripcion,
                "Pago acreditado sobre una inscripción cancelada",
                f"{inscripcion.alumna} pagó el pago #{pago.pk} de {inscripcion.edicion}, pero la "
                "inscripción estaba cancelada. No se reactivó: decidí si la reactivás o devolvés el dinero.",
            )
            return "pago sobre inscripción cancelada (aviso a la escuela)"

        if inscripcion.estado != Inscripcion.Estado.PENDIENTE_PAGO and Inscripcion.objects.filter(
            alumna_id=inscripcion.alumna_id, edicion_id=inscripcion.edicion_id, estado__in=ESTADOS_ACTIVOS
        ).exclude(pk=inscripcion.pk).exists():
            # Pagó una reserva vencida pero ya se volvió a inscribir: no puede
            # haber dos inscripciones activas, decide la escuela.
            _avisar_despues_del_commit(
                inscripcion,
                "Pago acreditado sobre una reserva vencida",
                f"{inscripcion.alumna} pagó el pago #{pago.pk} de una reserva vencida de {inscripcion.edicion}, "
                "pero ya tiene otra inscripción activa en la misma cohorte. No se confirmó: revisá cuál "
                "corresponde y devolvé el pago que sobra.",
            )
            return "pago sobre reserva vencida con otra inscripción activa (aviso a la escuela)"

        sin_lugar = inscripcion.estado != Inscripcion.Estado.PENDIENTE_PAGO and not hay_lugar(edicion, ahora)
        inscripcion.estado = Inscripcion.Estado.CONFIRMADA
        inscripcion.confirmada_en = ahora
        inscripcion.save(update_fields=["estado", "confirmada_en", "updated_at"])
        generar_cuotas(inscripcion)

        if sin_lugar:
            _avisar_despues_del_commit(
                inscripcion,
                "Inscripción confirmada sin lugar disponible",
                f"{inscripcion.alumna} pagó después de que venciera su reserva y el cupo de "
                f"{inscripcion.edicion} ya estaba completo. La inscripción quedó confirmada porque el "
                "pago está acreditado: decidí si ampliás el cupo o le devolvés el dinero.",
            )
            return "confirmada sin lugar (aviso a la escuela)"
    return "confirmada"


def _avisar_despues_del_commit(inscripcion, asunto, mensaje):
    transaction.on_commit(lambda: avisar_a_la_escuela(inscripcion, asunto, mensaje))


def rechazar_pago(pago, *, mp_payment_id):
    with transaction.atomic():
        pago = Pago.objects.select_for_update().get(pk=pago.pk)
        if pago.estado != Pago.Estado.PENDIENTE:
            return f"sin cambios: el pago estaba {pago.estado}"
        pago.estado = Pago.Estado.RECHAZADO
        pago.mp_payment_id = mp_payment_id
        pago.save(update_fields=["estado", "mp_payment_id", "updated_at"])
    return "rechazado"


# ── Avisos ────────────────────────────────────────────────────────────────────


def avisar_a_la_escuela(inscripcion, asunto, mensaje):
    """Aviso por email a la escuela ante situaciones que requieren una decisión
    humana. (El bloque 5 suma los emails a las alumnas con plantillas.)"""
    escuela = inscripcion.edicion.curso.escuela
    send_mail(
        subject=f"[{escuela.nombre}] {asunto}",
        message=mensaje,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[escuela.email_contacto],
        fail_silently=True,
    )
