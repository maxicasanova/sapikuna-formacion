from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import Notificacion


class NotificacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notificacion
        fields = ["id", "titulo", "texto", "url", "created_at", "leida_en"]


class LeerSerializer(serializers.Serializer):
    hasta = serializers.IntegerField(min_value=1, max_value=2**63 - 1)


class NotificacionesView(APIView):
    """GET /api/v1/notificaciones/ — las últimas de quien está logueado."""

    def get(self, request):
        avisos, sin_leer = services.ultimas(request.user)
        return Response({"sin_leer": sin_leer, "resultados": NotificacionSerializer(avisos, many=True).data})


class LeerNotificacionesView(APIView):
    """POST /api/v1/notificaciones/leer/ {hasta: id} — marca las propias hasta esa."""

    def post(self, request):
        entrada = LeerSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        return Response({"leidas": services.marcar_leidas(request.user, entrada.validated_data["hasta"])})
