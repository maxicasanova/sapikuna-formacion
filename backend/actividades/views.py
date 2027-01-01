from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from archivos.models import Archivo
from archivos.views import servir
from core.exceptions import ErrorDeNegocio
from core.permissions import permiso_requerido

from . import services
from .models import Entrega
from .serializers import (
    ActividadEscuelaSerializer,
    CorregirSerializer,
    EntregaEscuelaSerializer,
    EntregarSerializer,
    actividad_para_alumna,
    entrega_para_alumna,
    persona,
)

PuedeGestionar = permiso_requerido(services.PERMISO, "No tenés permiso para gestionar actividades.")


# ── Panel ─────────────────────────────────────────────────────────────────────


class ActividadEscuelaViewSet(viewsets.ModelViewSet):
    """TODO multi-escuela: filtrar por la escuela del usuario (como el resto del campus)."""

    permission_classes = [PuedeGestionar]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    serializer_class = ActividadEscuelaSerializer

    def get_queryset(self):
        qs = services.actividades_de_la_escuela()
        edicion = self.request.query_params.get("edicion")
        if self.action == "list" and edicion:
            try:
                qs = qs.filter(modulo__edicion_id=int(edicion))
            except ValueError:
                raise ErrorDeNegocio("Filtro inválido.", code="edicion_invalido", status_code=400)
        return qs

    def perform_create(self, serializer):
        services.anunciar_actividades(solo=serializer.save())

    def perform_update(self, serializer):
        actividad = services.actualizar_actividad(serializer.instance, serializer.validated_data)
        serializer.instance = self.get_queryset().get(pk=actividad.pk)

    def perform_destroy(self, actividad):
        services.borrar_actividad(actividad)

    @action(detail=True, methods=["get"])
    def entregas(self, request, pk=None):
        actividad = self.get_object()
        entregas, faltan = services.entregas_de(actividad)
        return Response(
            {
                "actividad": self.get_serializer(actividad).data,
                "entregas": EntregaEscuelaSerializer(entregas, many=True).data,
                "faltan": [persona(a) for a in faltan],
            }
        )


class CorregirEntregaView(APIView):
    """POST /escuela/entregas/{id}/corregir/ {estado, devolucion, version}."""

    permission_classes = [PuedeGestionar]

    def post(self, request, entrega_id):
        entrega = get_object_or_404(Entrega, pk=entrega_id)
        entrada = CorregirSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        entrega = services.corregir(entrega, request.user, **entrada.validated_data)
        return Response(EntregaEscuelaSerializer(entrega).data)


class ArchivoEntregaEscuelaView(APIView):
    permission_classes = [PuedeGestionar]

    def get(self, request, archivo_id):
        # Solo lo que se entregó: un archivo subido y no enviado no es de la escuela.
        archivo = get_object_or_404(Archivo, pk=archivo_id, tipo=Archivo.Tipo.ENTREGA, de_entrega__isnull=False)
        return servir(archivo, publico=False)


# ── Alumna ────────────────────────────────────────────────────────────────────


class ActividadesDeCohorteView(APIView):
    """GET /actividades/ediciones/{id}/ — solo inscriptas confirmadas."""

    def get(self, request, edicion_id):
        return Response(
            [actividad_para_alumna(a, e) for a, e in services.actividades_para_alumna(request.user, edicion_id)]
        )


class LimiteSubidas(UserRateThrottle):
    # La tasa vive acá: prod.py reemplaza entero DEFAULT_THROTTLE_RATES.
    scope = "subidas-entregas"
    rate = "100/hour"


class LimiteEntregas(UserRateThrottle):
    scope = "entregas"
    rate = "60/hour"


class SubirArchivoEntregaView(APIView):
    """POST /actividades/archivos/ (multipart, campo `archivo`)."""

    parser_classes = [MultiPartParser]
    throttle_classes = [LimiteSubidas]

    def post(self, request):
        archivo = services.subir_archivo(request.user, request.FILES.get("archivo"))
        return Response(
            {
                "id": str(archivo.pk),
                "nombre": archivo.nombre,
                "content_type": archivo.content_type,
                "tamanio_bytes": archivo.tamanio_bytes,
                "url": f"/api/v1/actividades/archivos/{archivo.pk}/",
            },
            status=status.HTTP_201_CREATED,
        )


class ArchivoEntregaAlumnaView(APIView):
    """GET /actividades/archivos/{id}/ — solo quien lo subió."""

    def get(self, request, archivo_id):
        archivo = get_object_or_404(Archivo, pk=archivo_id, tipo=Archivo.Tipo.ENTREGA, subido_por=request.user)
        return servir(archivo, publico=False)


class EntregarView(APIView):
    """POST /actividades/{id}/entregar/ {comentario, archivos: [ids]}."""

    throttle_classes = [LimiteEntregas]

    def post(self, request, actividad_id):
        entrada = EntregarSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        entrega = services.entregar(request.user, actividad_id, **entrada.validated_data)
        return Response(entrega_para_alumna(entrega))
