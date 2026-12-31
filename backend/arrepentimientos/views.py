from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .serializers import SolicitudArrepentimientoSerializer
from .services import registrar_arrepentimiento


class LimiteArrepentimiento(SimpleRateThrottle):
    """Límite propio por IP, separado del de login: alguien que falló al
    iniciar sesión no puede quedar bloqueado para arrepentirse. La tasa vive
    acá (no en DEFAULT_THROTTLE_RATES) para no depender de cada settings."""

    scope = "arrepentimiento"
    rate = "10/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


@method_decorator(csrf_protect, name="dispatch")
class ArrepentimientoView(APIView):
    """POST /api/v1/publico/arrepentimiento/ — sin cuenta (la norma prohíbe
    exigir registración)."""

    permission_classes = [AllowAny]
    throttle_classes = [LimiteArrepentimiento]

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
