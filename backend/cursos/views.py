from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from escuelas.models import Escuela

from . import pagina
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


class PortadaView(APIView):
    """GET /api/v1/publico/escuelas/{slug}/portada/ — sin login: cohorte
    destacada y textos de la página principal."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        escuela = get_object_or_404(Escuela, slug=slug, activa=True)
        return Response(pagina.portada(escuela))
