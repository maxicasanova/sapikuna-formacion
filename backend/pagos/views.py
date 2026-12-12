import logging

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .mercadopago_client import FirmaInvalidaError, MercadoPagoError
from .services import WebhookInvalidoError, procesar_webhook

logger = logging.getLogger(__name__)


class WebhookMercadoPagoView(APIView):
    """POST /api/v1/pagos/webhook/mercadopago/{escuela}/

    Sin autenticación ni CSRF (lo llama Mercado Pago): la seguridad es la firma
    x-signature, que se valida antes de procesar nada.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = []

    def post(self, request, escuela):
        try:
            resultado = procesar_webhook(
                escuela_slug=escuela,
                query_params=request.query_params,
                headers=request.headers,
                body=request.data if isinstance(request.data, dict) else {},
            )
        except FirmaInvalidaError as error:
            logger.warning("Webhook de Mercado Pago con firma inválida: %s", error)
            return Response({"code": "firma_invalida", "detail": "Firma inválida."}, status=status.HTTP_401_UNAUTHORIZED)
        except WebhookInvalidoError as error:
            logger.warning("Webhook de Mercado Pago inválido: %s", error)
            return Response(
                {"code": "webhook_invalido", "detail": "Notificación inválida."}, status=status.HTTP_400_BAD_REQUEST
            )
        except MercadoPagoError:
            # Mercado Pago reintenta ante un error: no perdemos el aviso.
            logger.exception("Error consultando el pago notificado a Mercado Pago")
            return Response({"code": "mercadopago_no_disponible", "detail": "Reintentar."}, status=503)
        logger.info("Webhook de Mercado Pago procesado: %s", resultado)
        return Response({"detail": "ok", "resultado": resultado})
