from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Pago
from .services import pagar_cuota


class PagarCuotaView(APIView):
    """POST /api/v1/pagos/{id}/pagar/ — link de Mercado Pago para una cuota
    propia. Una cuota de otra persona da 404 (ni se confirma que exista)."""

    def post(self, request, pk):
        pago = get_object_or_404(Pago, pk=pk, inscripcion__alumna=request.user)
        return Response({"checkout_url": pagar_cuota(pago)})
