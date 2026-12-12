from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Edicion
from .serializers import EdicionPublicaSerializer


class EdicionPublicaView(APIView):
    """GET /api/v1/publico/ediciones/{slug}/ — sin login."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        edicion = get_object_or_404(
            Edicion.objects.select_related("curso__escuela"),
            slug=slug,
            curso__publicado=True,
            curso__escuela__activa=True,
        )
        return Response(EdicionPublicaSerializer(edicion).data)
