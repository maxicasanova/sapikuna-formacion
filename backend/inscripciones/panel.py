"""Servicios del panel de la escuela: resumen, exportación, ofrecer lugar y cancelar.

Orden de locks del proyecto: edición → inscripción → pago (igual que
crear_inscripcion y aprobar_pago), para no generar deadlocks.
"""
import csv
import io
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from cursos.models import Edicion
from cursos.services import hay_lugar, lugares_ocupados
from pagos.models import Pago
from pagos.services import crear_pago_inicial, preparar_checkout

from . import emails
from .models import Inscripcion


def resumen_edicion(edicion, ahora=None):
    ahora = ahora or timezone.now()
    inscripciones = edicion.inscripciones.all()
    recaudado = (
        Pago.objects.filter(inscripcion__edicion=edicion, estado=Pago.Estado.APROBADO)
        .values("moneda")
        .annotate(total=Sum(F("monto") - F("monto_devuelto")))
        .order_by("moneda")
    )
    return {
        "edicion": {"id": edicion.pk, "nombre": edicion.nombre, "curso": edicion.curso.nombre},
        "cupo": edicion.cupo,
        "lugares_ocupados": lugares_ocupados(edicion, ahora),
        "hay_lugar": hay_lugar(edicion, ahora),
        "confirmadas": inscripciones.filter(estado=Inscripcion.Estado.CONFIRMADA).count(),
        "pendientes": inscripciones.filter(
            estado=Inscripcion.Estado.PENDIENTE_PAGO, reserva_vence_en__gt=ahora
        ).count(),
        "lista_espera": inscripciones.filter(estado=Inscripcion.Estado.LISTA_ESPERA).count(),
        "vencidas": inscripciones.filter(estado=Inscripcion.Estado.VENCIDA).count(),
        "canceladas": inscripciones.filter(estado=Inscripcion.Estado.CANCELADA).count(),
        "cuotas_vencidas": Pago.objects.filter(
            inscripcion__edicion=edicion,
            inscripcion__estado=Inscripcion.Estado.CONFIRMADA,
            concepto=Pago.Concepto.CUOTA,
            estado__in=[Pago.Estado.PENDIENTE, Pago.Estado.RECHAZADO],
            vencimiento__lt=timezone.localdate(),
        ).count(),
        # Montos como texto exacto (nunca float), igual que el resto de la API.
        "recaudado": [{"moneda": r["moneda"], "total": f"{r['total']:.2f}"} for r in recaudado],
    }


# ── Exportación CSV ───────────────────────────────────────────────────────────

COLUMNAS_CSV = [
    "ID", "Estado", "Fecha de inscripción", "Confirmada el", "Nombre", "Apellido", "Email",
    "Documento", "Teléfono", "País", "Provincia / ciudad", "Experiencia previa", "Cómo nos conoció",
    "Plan", "Moneda", "Pagado", "Pendiente",
]


def _celda_segura(valor):
    """Evita la inyección de fórmulas al abrir el CSV en Excel (un nombre que
    empieza con "=" se ejecutaría como fórmula)."""
    texto = "" if valor is None else str(valor)
    # Excel ignora espacios y saltos de línea al principio: se miran después de sacarlos.
    # Efecto aceptado: un teléfono "+54 9 ..." se ve como "'+54 9 ..." en Excel.
    if texto.lstrip()[:1] in ("=", "+", "-", "@") or texto[:1] in ("\t", "\r", "\n"):
        return "'" + texto
    return texto


def _fecha(momento):
    return timezone.localtime(momento).strftime("%d/%m/%Y %H:%M") if momento else ""


def _monto(valor):
    return f"{valor:.2f}".replace(".", ",")


def exportar_csv(queryset):
    """CSV para Excel en español: UTF-8 con BOM y separador ";"."""
    salida = io.StringIO()
    salida.write("﻿")
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(COLUMNAS_CSV)
    for insc in queryset:
        pagado = sum((p.monto - p.monto_devuelto for p in insc.pagos.all() if p.estado == Pago.Estado.APROBADO), Decimal("0"))
        pendiente = sum((p.monto for p in insc.pagos.all() if p.estado == Pago.Estado.PENDIENTE), Decimal("0"))
        escritor.writerow(
            [_celda_segura(v) for v in [
                insc.pk,
                insc.get_estado_display(),
                _fecha(insc.created_at),
                _fecha(insc.confirmada_en),
                insc.alumna.first_name,
                insc.alumna.last_name,
                insc.alumna.email,
                insc.documento,
                insc.telefono,
                insc.pais,
                insc.provincia_ciudad,
                insc.get_experiencia_previa_display(),
                insc.get_como_nos_conocio_display() if insc.como_nos_conocio else "",
                insc.plan.nombre,
                insc.plan.moneda,
                _monto(pagado),
                _monto(pendiente),
            ]]
        )
    return salida.getvalue()


# ── Acciones ──────────────────────────────────────────────────────────────────


def ofrecer_lugar(inscripcion, ahora=None):
    """Lista de espera → pendiente de pago con una reserva nueva (de
    `horas_reserva_lugar_ofrecido`, 48 h por defecto), el primer pago creado y
    un email con el link para pagar. Solo si hay lugar; se puede ofrecer aunque
    la inscripción ya esté cerrada (decisión de la escuela: cubrir bajas)."""
    ahora = ahora or timezone.now()
    with transaction.atomic():
        edicion = Edicion.objects.select_for_update(of=("self",)).get(pk=inscripcion.edicion_id)
        inscripcion = Inscripcion.objects.select_for_update().get(pk=inscripcion.pk)
        if inscripcion.estado != Inscripcion.Estado.LISTA_ESPERA:
            raise ErrorDeNegocio(
                "Solo se puede ofrecer un lugar a una inscripción en lista de espera.", code="no_en_lista_espera"
            )
        if not hay_lugar(edicion, ahora):
            raise ErrorDeNegocio("No hay lugares disponibles en esta cohorte.", code="sin_lugar")
        inscripcion.estado = Inscripcion.Estado.PENDIENTE_PAGO
        inscripcion.reserva_vence_en = ahora + timedelta(hours=edicion.horas_reserva_lugar_ofrecido)
        inscripcion.save(update_fields=["estado", "reserva_vence_en", "updated_at"])
        pago = crear_pago_inicial(inscripcion)
    # Fuera de la transacción del cupo, igual que en la inscripción.
    emails.lugar_liberado(inscripcion, preparar_checkout(pago))
    return inscripcion


def cancelar_inscripcion(inscripcion, *, usuario, ahora=None):
    """Cancela una inscripción no cancelada y sus pagos pendientes. Los pagos
    aprobados no se tocan: las devoluciones se hacen por fuera (spec)."""
    ahora = ahora or timezone.now()
    with transaction.atomic():
        Edicion.objects.select_for_update(of=("self",)).get(pk=inscripcion.edicion_id)
        inscripcion = Inscripcion.objects.select_for_update().get(pk=inscripcion.pk)
        if inscripcion.estado == Inscripcion.Estado.CANCELADA:
            raise ErrorDeNegocio("La inscripción ya estaba cancelada.", code="ya_cancelada")
        estado_anterior = inscripcion.estado
        inscripcion.estado = Inscripcion.Estado.CANCELADA
        inscripcion.cancelada_en = ahora
        inscripcion.cancelada_por = usuario
        inscripcion.save(update_fields=["estado", "cancelada_en", "cancelada_por", "updated_at"])
        Pago.objects.filter(
            inscripcion=inscripcion, estado__in=[Pago.Estado.PENDIENTE, Pago.Estado.RECHAZADO]
        ).update(
            estado=Pago.Estado.CANCELADO, updated_at=ahora
        )
        # on_commit: sale solo si la cancelación queda guardada.
        emails.inscripcion_cancelada(inscripcion, estado_anterior)
    return inscripcion
