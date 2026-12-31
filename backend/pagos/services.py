import calendar
import logging
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from cursos.models import Edicion, PlanPago
from cursos.services import hay_lugar, monto_primer_pago

from inscripciones import emails
from inscripciones.emails import formato_monto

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
    if meses == 0:
        return fecha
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
    # Se relee: entre la transacción que creó el pago y este punto la escuela
    # pudo haber cancelado la inscripción (no generar un link pagable para eso).
    pago.refresh_from_db(fields=["estado", "mp_checkout_url", "mp_preference_id", "updated_at"])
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
            # La vuelta del primer pago confirma la inscripción; la de una cuota
            # vuelve a "Mis inscripciones" (donde se ve el estado de cada cuota).
            back_url=(
                f"{settings.FRONTEND_URL}/inscripciones/{inscripcion.pk}/resultado"
                if es_pago_inicial(pago)
                else f"{settings.FRONTEND_URL}/mis-inscripciones?pago={pago.pk}"
            ),
            email_pagador=inscripcion.alumna.email,
            expira_en=expira_en,
            idempotency_key=f"{pago.external_reference}-{intento}",
        )
    except mercadopago_client.MercadoPagoError:
        logger.exception("No se pudo crear la preferencia del pago %s", pago.pk)
        return None

    # Se guarda solo si el pago sigue pendiente: si el webhook lo aprobó (o la
    # escuela lo canceló) mientras se creaba la preferencia, no se entrega el link.
    guardados = Pago.objects.filter(pk=pago.pk, estado=Pago.Estado.PENDIENTE).update(
        mp_preference_id=preferencia["id"], mp_checkout_url=preferencia["init_point"], updated_at=timezone.now()
    )
    if not guardados:
        return None
    pago.mp_preference_id = preferencia["id"]
    pago.mp_checkout_url = preferencia["init_point"]
    return pago.mp_checkout_url


def preparar_reintento(pago):
    """Solo para pagos rechazados: lo deja pendiente y sin preferencia, para
    que preparar_checkout cree una nueva. Un pago pendiente conserva su link
    (regenerarlo dejaría dos links pagables para el mismo pago)."""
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

    datos = body.get("data")
    data_id = query_params.get("data.id") or (datos.get("id") if isinstance(datos, dict) else None)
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

    try:
        pago_mp = mercadopago_client.obtener_pago(configuracion, data_id)
    except mercadopago_client.MercadoPagoError as error:
        if error.status_code == 404:
            # Ids de prueba del panel de Mercado Pago: no hay nada que hacer, y
            # responder error haría que Mercado Pago reintente para siempre.
            logger.warning("Webhook de un pago inexistente en Mercado Pago: %s", data_id)
            return "ignorado: pago inexistente en Mercado Pago"
        raise
    referencia = pago_mp.get("external_reference") or ""
    pago = _pago_por_referencia(referencia, configuracion.escuela_id)
    if pago is None:
        logger.warning("Webhook con external_reference no reconocida: %r (escuela %s)", referencia, escuela_slug)
        return "ignorado: referencia no reconocida"
    estado_mp = pago_mp.get("status")

    def releer():
        return mercadopago_client.obtener_pago(configuracion, data_id)

    if estado_mp == "approved":
        resultado = aprobar_pago(pago, pago_mp, mp_payment_id=str(data_id))
        # Una devolución parcial llega con el pago todavía "approved".
        # Y si antes figuraba algo devuelto (contracargo ganado), se corrige.
        if _monto_devuelto(pago_mp) or pago.monto_devuelto:
            resultado += "; " + registrar_devolucion(pago, pago_mp, mp_payment_id=str(data_id), releer=releer)
        return resultado
    if estado_mp in ("refunded", "charged_back"):
        return registrar_devolucion(pago, pago_mp, mp_payment_id=str(data_id), releer=releer)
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
        return None
    return pago


def _monto_de(pago_mp):
    try:
        return Decimal(str(pago_mp.get("transaction_amount")))
    except (InvalidOperation, TypeError):
        return None


def aprobar_pago(pago, pago_mp, *, mp_payment_id):
    """Registra un pago aprobado por Mercado Pago, todo en una sola transacción.

    Orden de locks en todo el proyecto: edición → inscripción → pago (el mismo
    que crear_inscripcion y reintentar_pago), para no generar deadlocks.

    Nunca se pierde un pago: si la reserva había vencido y ya no hay lugar, la
    inscripción se confirma igual y se avisa a la escuela. Un pago sobre una
    inscripción cancelada, o sobre una reserva vencida cuando la alumna ya se
    volvió a inscribir, se registra como aprobado pero no reactiva nada y se
    avisa. Los avisos salen recién después del commit.
    """
    from inscripciones.models import ESTADOS_ACTIVOS, Inscripcion

    ids = Pago.objects.filter(pk=pago.pk).values("inscripcion_id", "inscripcion__edicion_id").get()
    with transaction.atomic():
        edicion = Edicion.objects.select_for_update(of=("self",)).get(pk=ids["inscripcion__edicion_id"])
        inscripcion = Inscripcion.objects.select_for_update().get(pk=ids["inscripcion_id"])
        pago = Pago.objects.select_for_update().get(pk=pago.pk)

        if pago.estado == Pago.Estado.APROBADO:
            if pago.mp_payment_id and pago.mp_payment_id != mp_payment_id:
                if _monto_devuelto(pago_mp):  # ya se está devolviendo: el aviso salió antes
                    return "pago duplicado, con devolución"
                logger.error("Pago %s cobrado dos veces: %s y %s", pago.pk, pago.mp_payment_id, mp_payment_id)
                emails.a_la_escuela(
                    inscripcion,
                    "Pago cobrado dos veces",
                    f"Mercado Pago aprobó una segunda operación ({mp_payment_id}) para el pago #{pago.pk} "
                    f"de {inscripcion.alumna}, que ya estaba pagado con la operación {pago.mp_payment_id}. "
                    f"Revisalo y devolvé la operación {mp_payment_id}, que es la que sobra.",
                )
                return "pago duplicado (aviso a la escuela)"
            return "idempotente: ya estaba aprobado"

        monto_mp = _monto_de(pago_mp)
        moneda_mp = pago_mp.get("currency_id")
        estaba_cancelado = pago.estado == Pago.Estado.CANCELADO
        if monto_mp != pago.monto or moneda_mp != pago.moneda:
            logger.error(
                "Pago %s aprobado por un monto distinto: esperado %s %s, recibido %s %s",
                pago.pk, pago.moneda, pago.monto, moneda_mp, monto_mp,
            )
            emails.a_la_escuela(
                inscripcion,
                "Pago con monto distinto al esperado",
                f"Mercado Pago aprobó {moneda_mp} {formato_monto(monto_mp) if monto_mp is not None else '(sin monto)'} "
                f"para el pago #{pago.pk} (esperado {pago.moneda} {formato_monto(pago.monto)}). No se confirmó: revisalo en Mercado Pago "
                f"(operación {mp_payment_id}).",
            )
            return "no confirmado: monto distinto"

        ahora = timezone.now()
        pago.estado = Pago.Estado.APROBADO
        pago.mp_payment_id = mp_payment_id
        pago.aprobado_en = ahora
        pago.save(update_fields=["estado", "mp_payment_id", "aprobado_en", "updated_at"])

        if not es_pago_inicial(pago):
            if estaba_cancelado or inscripcion.estado == Inscripcion.Estado.CANCELADA:
                emails.a_la_escuela(
                    inscripcion,
                    "Pago acreditado sobre una inscripción cancelada",
                    f"{inscripcion.alumna} pagó el pago #{pago.pk} ({pago.get_concepto_display()} "
                    f"{pago.numero_cuota or ''}) de {inscripcion.edicion}, pero la inscripción o ese pago "
                    "estaban cancelados. Revisalo y, si corresponde, devolvé el dinero.",
                )
                return "cuota sobre inscripción cancelada (aviso a la escuela)"
            emails.cuota_acreditada(inscripcion, pago)
            return "cuota aprobada"
        if inscripcion.estado == Inscripcion.Estado.CONFIRMADA:
            return "pago inicial aprobado (ya estaba confirmada)"
        if inscripcion.estado == Inscripcion.Estado.CANCELADA:
            emails.a_la_escuela(
                inscripcion,
                "Pago acreditado sobre una inscripción cancelada",
                f"{inscripcion.alumna} pagó el pago #{pago.pk} de {inscripcion.edicion}, pero la "
                "inscripción estaba cancelada. No se reactivó: decidí si la reactivás o devolvés el dinero.",
            )
            return "pago sobre inscripción cancelada (aviso a la escuela)"

        reserva_perdida = (
            inscripcion.estado != Inscripcion.Estado.PENDIENTE_PAGO
            or inscripcion.reserva_vence_en is None
            or inscripcion.reserva_vence_en <= ahora
        )
        if reserva_perdida and Inscripcion.objects.filter(
            alumna_id=inscripcion.alumna_id, edicion_id=inscripcion.edicion_id, estado__in=ESTADOS_ACTIVOS
        ).exclude(pk=inscripcion.pk).exists():
            # Pagó una reserva vencida pero ya se volvió a inscribir: no puede
            # haber dos inscripciones activas, decide la escuela.
            emails.a_la_escuela(
                inscripcion,
                "Pago acreditado sobre una reserva vencida",
                f"{inscripcion.alumna} pagó el pago #{pago.pk} de una reserva vencida de {inscripcion.edicion}, "
                "pero ya tiene otra inscripción activa en la misma cohorte. No se confirmó: revisá cuál "
                "corresponde y devolvé el pago que sobra.",
            )
            return "pago sobre reserva vencida con otra inscripción activa (aviso a la escuela)"

        # Con la reserva vencida su lugar ya no cuenta como ocupado: si otra
        # persona lo tomó, hay_lugar da False.
        sin_lugar = reserva_perdida and not hay_lugar(edicion, ahora)
        inscripcion.estado = Inscripcion.Estado.CONFIRMADA
        inscripcion.confirmada_en = ahora
        inscripcion.save(update_fields=["estado", "confirmada_en", "updated_at"])
        generar_cuotas(inscripcion)
        emails.inscripcion_confirmada(inscripcion, pago)

        if sin_lugar:
            emails.a_la_escuela(
                inscripcion,
                "Inscripción confirmada sin lugar disponible",
                f"{inscripcion.alumna} pagó después de que venciera su reserva y el cupo de "
                f"{inscripcion.edicion} ya estaba completo. La inscripción quedó confirmada porque el "
                "pago está acreditado: decidí si ampliás el cupo o le devolvés el dinero.",
            )
            return "confirmada sin lugar (aviso a la escuela)"
        emails.nueva_inscripcion_confirmada(inscripcion, pago)
    return "confirmada"


def rechazar_pago(pago, *, mp_payment_id):
    with transaction.atomic():
        pago = Pago.objects.select_for_update().get(pk=pago.pk)
        if pago.estado != Pago.Estado.PENDIENTE:
            return f"sin cambios: el pago estaba {pago.estado}"
        pago.estado = Pago.Estado.RECHAZADO
        pago.mp_payment_id = mp_payment_id
        pago.save(update_fields=["estado", "mp_payment_id", "updated_at"])
    return "rechazado"


def _monto_devuelto(pago_mp):
    """Cuánto devolvió Mercado Pago según la operación (None si no se informa)."""
    try:
        return Decimal(str(pago_mp.get("transaction_amount_refunded") or 0))
    except InvalidOperation:
        return None


def _monto_a_registrar(pago, pago_mp):
    """(devuelto, contracargo, status_detail) según la operación, o None si el monto es ilegible."""
    contracargo = pago_mp.get("status") == "charged_back"
    informado = _monto_devuelto(pago_mp)
    if informado is None:
        return None
    detalle = pago_mp.get("status_detail")
    # Contracargo sin ganar, o devolución total sin el detalle del monto: es todo.
    total = (contracargo and detalle != "reimbursed") or (pago_mp.get("status") == "refunded" and not informado)
    return (pago.monto if total else min(informado, pago.monto)), contracargo, detalle


def registrar_devolucion(pago, pago_mp, *, mp_payment_id, releer=None):
    """Anota una devolución o un contracargo y avisa a la escuela, que decide qué
    hacer con la inscripción: acá no se cancela nada. Idempotente: solo avisa
    cuando el monto devuelto cambia. Puede bajar: un contracargo ganado
    (status_detail "reimbursed") devuelve el dinero a la escuela.

    Cada cambio se anota con el estado al día: dos avisos de la misma operación
    pueden leer Mercado Pago en un orden y tomar el lock en el otro, y un aviso
    viejo (por ejemplo "approved" sin devoluciones, o un contracargo "in_process"
    que llega después del "reimbursed") no puede deshacer lo que ya se anotó. Con
    `releer`, si el monto cambiaría se vuelve a consultar Mercado Pago con el lock
    tomado y se usa esa respuesta."""
    with transaction.atomic():
        pago = (
            Pago.objects.select_for_update(of=("self",))
            .select_related("inscripcion__alumna", "inscripcion__plan", "inscripcion__edicion__curso__escuela")
            .get(pk=pago.pk)
        )
        if pago.estado != Pago.Estado.APROBADO or pago.mp_payment_id != mp_payment_id:
            # Por ejemplo, la devolución del segundo cobro de un pago cobrado dos veces.
            logger.warning("Devolución de la operación %s, que no es la que pagó el pago %s", mp_payment_id, pago.pk)
            return "devolución ignorada: no es la operación acreditada"

        calculado = _monto_a_registrar(pago, pago_mp)
        if calculado is not None and calculado[0] != pago.monto_devuelto and releer is not None:
            # Si Mercado Pago no responde, se levanta el error: el webhook falla y
            # Mercado Pago lo reintenta, sin anotar nada con datos viejos.
            calculado = _monto_a_registrar(pago, releer())
        if calculado is None:
            logger.error("Monto devuelto ilegible en la operación %s", mp_payment_id)
            return "sin cambios: monto devuelto ilegible"
        devuelto, contracargo, detalle = calculado
        if devuelto == pago.monto_devuelto:
            return "devolución ya registrada"
        recuperado = devuelto < pago.monto_devuelto
        pago.monto_devuelto = devuelto
        pago.save(update_fields=["monto_devuelto", "updated_at"])

        inscripcion = pago.inscripcion
        if recuperado:
            emails.a_la_escuela(
                inscripcion,
                "Dinero recuperado en Mercado Pago",
                f"El pago #{pago.pk} de {inscripcion.alumna} (operación {mp_payment_id}) figuraba como devuelto y "
                f"Mercado Pago lo volvió a acreditar. Devuelto ahora: {pago.moneda} {formato_monto(devuelto)} "
                f"de {formato_monto(pago.monto)}.",
            )
            return "dinero recuperado"
        que_hacer = (
            "La disputa sigue abierta: respondela en Mercado Pago y esperá el resultado antes de decidir."
            if contracargo and detalle == "in_process"
            else "Si corresponde, cancelala desde el panel."
        )
        que_paso = "Hubo un contracargo (la persona desconoció el pago)" if contracargo else "Se devolvió dinero"
        emails.a_la_escuela(
            inscripcion,
            "Contracargo en Mercado Pago" if contracargo else "Pago devuelto en Mercado Pago",
            f"{que_paso} en el pago #{pago.pk} de {inscripcion.alumna}: {pago.moneda} {formato_monto(devuelto)} "
            f"de {formato_monto(pago.monto)} (operación {mp_payment_id}). La inscripción no se modificó. "
            f"{que_hacer}",
        )
    return "contracargo registrado" if contracargo else "devolución registrada"


# ── Cuotas ───────────────────────────────────────────────────────────────────


def pagar_cuota(pago):
    """Link de Mercado Pago para que la alumna pague una cuota (2 en adelante,
    o todas en el plan de matrícula + cuotas). Solo con la inscripción
    confirmada. Si el intento anterior fue rechazado, genera un link nuevo.

    Orden de locks del proyecto: edición → inscripción → pago (así una
    cancelación simultánea no deja un link pagable para una inscripción cancelada).
    """
    from core.exceptions import ErrorDeNegocio
    from inscripciones.models import Inscripcion

    ids = Pago.objects.filter(pk=pago.pk).values("inscripcion_id", "inscripcion__edicion_id").get()
    with transaction.atomic():
        Edicion.objects.select_for_update(of=("self",)).get(pk=ids["inscripcion__edicion_id"])
        inscripcion = Inscripcion.objects.select_for_update().get(pk=ids["inscripcion_id"])
        pago = Pago.objects.select_for_update().select_related("inscripcion").get(pk=pago.pk)
        if pago.concepto != Pago.Concepto.CUOTA or es_pago_inicial(pago):
            raise ErrorDeNegocio("Este pago no es una cuota.", code="no_es_cuota")
        if inscripcion.estado != Inscripcion.Estado.CONFIRMADA:
            raise ErrorDeNegocio("La inscripción no está confirmada.", code="inscripcion_no_confirmada")
        if pago.estado == Pago.Estado.APROBADO:
            raise ErrorDeNegocio("Esta cuota ya está paga.", code="cuota_pagada")
        if pago.estado not in (Pago.Estado.PENDIENTE, Pago.Estado.RECHAZADO):
            raise ErrorDeNegocio("Esta cuota no se puede pagar.", code="cuota_no_pagable")
        if pago.estado == Pago.Estado.RECHAZADO:
            preparar_reintento(pago)
    url = preparar_checkout(pago)
    if url is None:
        pago.refresh_from_db(fields=["estado"])
        if pago.estado == Pago.Estado.APROBADO:
            raise ErrorDeNegocio("Esta cuota ya está paga.", code="cuota_pagada")
        if pago.estado != Pago.Estado.PENDIENTE:
            raise ErrorDeNegocio("Esta cuota no se puede pagar.", code="cuota_no_pagable")
        raise ErrorDeNegocio(
            "No pudimos generar el link de pago. Probá de nuevo en un rato.",
            code="mercadopago_no_disponible",
            status_code=503,
        )
    return url


DIAS_AVISO_PREVIO = 5
# Solo se avisa de cuotas vencidas hace poco: el primer día en producción no
# se manda un email por cada cuota vieja (por ejemplo, cobradas por fuera).
DIAS_VENTANA_AVISO_VENCIDA = 7


def recordar_vencimientos(hoy=None):
    """Tarea diaria. Por cada cuota pendiente o rechazada de una inscripción
    confirmada: un aviso DIAS_AVISO_PREVIO días antes del vencimiento y otro al
    día siguiente de vencer si sigue impaga. Cada aviso sale una sola vez.

    No avisa como "vencida" una cuota que ya estaba vencida cuando se confirmó
    la inscripción (inscripción tardía): esa alumna se inscribió sabiéndolo.
    """
    from inscripciones.models import Inscripcion

    hoy = hoy or timezone.localdate()
    ahora = timezone.now()
    base = Pago.objects.select_related(
        "inscripcion__alumna", "inscripcion__edicion__curso__escuela", "inscripcion__plan"
    ).filter(
        concepto=Pago.Concepto.CUOTA,
        estado__in=[Pago.Estado.PENDIENTE, Pago.Estado.RECHAZADO],
        inscripcion__estado=Inscripcion.Estado.CONFIRMADA,
        vencimiento__isnull=False,
    )
    enviados = {"recordatorios": 0, "vencidas": 0}

    proximas = base.filter(
        recordatorio_enviado_en__isnull=True,
        vencimiento__gte=hoy,
        vencimiento__lte=hoy + timedelta(days=DIAS_AVISO_PREVIO),
    )
    for pago in proximas:
        if _avisar_una_vez(pago, "recordatorio_enviado_en", emails.recordatorio_cuota, ahora):
            enviados["recordatorios"] += 1

    vencidas = base.filter(
        aviso_vencida_enviado_en__isnull=True,
        vencimiento__lt=hoy,
        vencimiento__gte=hoy - timedelta(days=DIAS_VENTANA_AVISO_VENCIDA),
    )
    for pago in vencidas:
        confirmada = pago.inscripcion.confirmada_en
        if confirmada and pago.vencimiento < timezone.localtime(confirmada).date():
            continue
        if _avisar_una_vez(pago, "aviso_vencida_enviado_en", emails.cuota_vencida, ahora):
            enviados["vencidas"] += 1
    return enviados


def _avisar_una_vez(pago, campo, enviar, ahora):
    """Marca y encola en la misma transacción: si dos tareas corrieran a la
    vez, solo una gana. Un error con una cuota no frena a las demás."""
    try:
        with transaction.atomic():
            if not Pago.objects.filter(pk=pago.pk, **{f"{campo}__isnull": True}).update(**{campo: ahora}):
                return False
            enviar(pago.inscripcion, pago)
            return True
    except Exception:
        logger.exception("No se pudo preparar el aviso %s del pago %s", campo, pago.pk)
        return False
