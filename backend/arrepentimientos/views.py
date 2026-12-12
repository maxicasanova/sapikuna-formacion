from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .serializers import SolicitudArrepentimientoSerializer
from .services import registrar_arrepentimiento


@method_decorator(csrf_protect, name="dispatch")
class ArrepentimientoView(APIView):
    """POST /api/v1/publico/arrepentimiento/ — sin cuenta (la norma prohíbe
    exigir registración). Mismo rate limit que login/registro."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        entrada = SolicitudArrepentimientoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = dict(entrada.validated_data)
        escuela = datos.pop("escuela")
        solicitud = registrar_arrepentimiento(escuela_slug=escuela, datos=datos, usuario=request.user)
        return Response(
            {"codigo": solicitud.codigo, "fecha": solicitud.created_at},
            status=status.HTTP_201_CREATED,
        )
