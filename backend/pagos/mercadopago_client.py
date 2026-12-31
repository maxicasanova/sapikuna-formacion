"""Único lugar que le habla a la API de Mercado Pago.

pagos/services.py nunca arma requests HTTP directo: pasa siempre por acá, y es
esto lo que se mockea en los tests. Adaptado del cliente de TuClub, con la
configuración por escuela (cada escuela tiene su propia cuenta).
"""
import hashlib
import hmac

import requests

API_BASE = "https://api.mercadopago.com"
TIMEOUT_SEGUNDOS = 10


class MercadoPagoError(Exception):
    """La API respondió con error o con una forma inesperada."""

    def __init__(self, mensaje, status_code=None):
        super().__init__(mensaje)
        self.status_code = status_code


class FirmaInvalidaError(Exception):
    """La notificación no trae una firma válida de Mercado Pago."""


def _headers(configuracion, idempotency_key=None):
    if not configuracion.access_token:
        raise MercadoPagoError("El access token de Mercado Pago no está configurado (Django Admin).")
    headers = {"Authorization": f"Bearer {configuracion.access_token}", "Content-Type": "application/json"}
    if idempotency_key:
        # Evita que un reintento de red cree dos preferencias para el mismo pago.
        headers["X-Idempotency-Key"] = idempotency_key
    return headers


def _post(configuracion, path, payload, idempotency_key=None):
    try:
        respuesta = requests.post(
            f"{API_BASE}{path}",
            json=payload,
            headers=_headers(configuracion, idempotency_key),
            timeout=TIMEOUT_SEGUNDOS,
        )
    except requests.RequestException as error:
        raise MercadoPagoError(f"Error de conexión con Mercado Pago: {error}") from error
    if respuesta.status_code >= 400:
        raise MercadoPagoError(
            f"Mercado Pago respondió {respuesta.status_code} en POST {path}: {respuesta.text[:500]}",
            status_code=respuesta.status_code,
        )
    return respuesta.json()


def _get(configuracion, path):
    try:
        respuesta = requests.get(f"{API_BASE}{path}", headers=_headers(configuracion), timeout=TIMEOUT_SEGUNDOS)
    except requests.RequestException as error:
        raise MercadoPagoError(f"Error de conexión con Mercado Pago: {error}") from error
    if respuesta.status_code >= 400:
        raise MercadoPagoError(
            f"Mercado Pago respondió {respuesta.status_code} en GET {path}: {respuesta.text[:500]}",
            status_code=respuesta.status_code,
        )
    return respuesta.json()


def crear_preferencia(
    configuracion,
    *,
    titulo,
    monto,
    moneda,
    external_reference,
    notification_url,
    back_url,
    email_pagador,
    expira_en,
    idempotency_key,
):
    """Checkout Pro: devuelve {"id": preference_id, "init_point": url}.

    `expira_en` (datetime aware) cierra el link cuando vence la reserva, para
    que nadie pague un lugar que ya se liberó.
    """
    payload = {
        "items": [{"title": titulo, "quantity": 1, "unit_price": float(monto), "currency_id": moneda}],
        "payer": {"email": email_pagador},
        "external_reference": external_reference,
        "notification_url": notification_url,
        "back_urls": {"success": back_url, "pending": back_url, "failure": back_url},
    }
    if back_url.startswith("https://"):
        # Mercado Pago rechaza auto_return con back_urls que no son https (dev).
        payload["auto_return"] = "approved"
    if expira_en is not None:
        payload["expires"] = True
        payload["expiration_date_to"] = expira_en.isoformat(timespec="milliseconds")
    datos = _post(configuracion, "/checkout/preferences", payload, idempotency_key=idempotency_key)
    try:
        return {"id": datos["id"], "init_point": datos["init_point"]}
    except KeyError as error:
        raise MercadoPagoError(f"Respuesta inesperada al crear la preferencia: falta {error}") from error


def obtener_pago(configuracion, mp_payment_id):
    """GET /v1/payments/{id}: se usan status, transaction_amount, currency_id y external_reference."""
    return _get(configuracion, f"/v1/payments/{mp_payment_id}")


def validar_firma_webhook(configuracion, *, x_signature, x_request_id, data_id):
    """Valida `x-signature` (HMAC-SHA256 del manifest id/request-id/ts) con el
    secreto de webhook de la escuela. Lanza FirmaInvalidaError si algo falta o no coincide."""
    secreto = configuracion.webhook_secret
    if not secreto:
        raise FirmaInvalidaError("El secreto de webhook de Mercado Pago no está configurado.")
    if not x_signature or not x_request_id or not data_id:
        raise FirmaInvalidaError("Faltan headers o parámetros para validar la firma.")

    partes = dict(parte.strip().split("=", 1) for parte in x_signature.split(",") if "=" in parte)
    ts, v1 = partes.get("ts"), partes.get("v1")
    if not ts or not v1:
        raise FirmaInvalidaError("El header x-signature no tiene el formato ts=...,v1=...")

    manifest = f"id:{str(data_id).lower()};request-id:{x_request_id};ts:{ts};"
    calculado = hmac.new(secreto.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculado, v1):
        raise FirmaInvalidaError("La firma de la notificación no coincide.")
