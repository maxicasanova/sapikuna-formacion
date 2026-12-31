from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from core.http import content_disposition
from escuelas.models import Escuela
from escuelas.views import PuedeGestionarOferta
from inscripciones.views_panel import PuedeExportar, PuedeGestionar, PuedeVer

from . import residencias, services
from .models import Interesada, Residencia
from .serializers import (
    AnotarseSerializer,
    InteresadaPanelSerializer,
    ResidenciaPanelSerializer,
    ResidenciaPublicaSerializer,
)


class LimiteAnotarse(SimpleRateThrottle):
    """Límite propio por IP (formulario público, sin cuenta)."""

    scope = "interesadas"
    rate = "10/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


@method_decorator(csrf_protect, name="dispatch")
class AnotarseView(APIView):
    """POST /api/v1/publico/escuelas/{slug}/interesadas/ — "Avisame cuando abra".
    La respuesta es siempre la misma, esté o no el email ya anotado."""

    permission_classes = [AllowAny]
    throttle_classes = [LimiteAnotarse]

    def post(self, request, slug):
        escuela = get_object_or_404(Escuela.objects.select_related("edicion_destacada"), slug=slug, activa=True)
        entrada = AnotarseSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        if not entrada.validated_data.get("sitio_web"):
            datos = entrada.validated_data
            residencia = None
            if datos.get("residencia"):
                residencia = residencias.visibles(escuela).filter(pk=datos["residencia"]).first()
                if residencia is None:
                    raise ValidationError({"residencia": ["Esa residencia ya no está publicada."]})
            services.anotar(escuela, datos["nombre"], datos["email"], motivo=datos["motivo"], residencia=residencia)
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


class ResidenciasPublicasView(APIView):
    """GET /api/v1/publico/escuelas/{slug}/residencias/ — sin login: solo las visibles."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        escuela = get_object_or_404(Escuela, slug=slug, activa=True)
        return Response(ResidenciaPublicaSerializer(residencias.visibles(escuela), many=True).data)


class ResidenciaPanelViewSet(viewsets.ModelViewSet):
    """Panel: cargar, editar y ocultar residencias. TODO multi-escuela: la escuela del usuario."""

    serializer_class = ResidenciaPanelSerializer
    permission_classes = [PuedeGestionarOferta]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Residencia.objects.filter(escuela__activa=True)

    def perform_create(self, serializer):
        escuela = Escuela.objects.filter(activa=True).first()
        if escuela is None:
            raise Http404
        serializer.save(escuela=escuela)

    def perform_destroy(self, instance):
        residencias.borrar(instance)


class InteresadaPanelViewSet(mixins.ListModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Panel: ver la lista (ver inscripciones), exportarla (exportar) y avisar o
    dar de baja (gestionar). TODO multi-escuela: filtrar por la escuela del usuario."""

    serializer_class = InteresadaPanelSerializer
    pagination_class = None

    def get_permissions(self):
        clases = [PuedeVer]
        if self.action == "exportar":
            clases.append(PuedeExportar)
        elif self.action in ("avisar", "estado_aviso", "destroy"):
            clases.append(PuedeGestionar)
        return [c() for c in clases]

    def get_queryset(self):
        qs = Interesada.objects.select_related("residencia")
        if self.action in ("list", "exportar") and self.request.query_params.get("pendientes") == "1":
            qs = qs.filter(avisada_en__isnull=True)
        return qs

    @action(detail=False, methods=["get"])
    def exportar(self, request):
        contenido = services.exportar_csv(self.get_queryset())
        respuesta = HttpResponse(contenido, content_type="text/csv; charset=utf-8")
        nombre = f"interesadas-{timezone.localdate():%Y-%m-%d}.csv"
        respuesta["Content-Disposition"] = content_disposition("attachment", nombre)
        return respuesta

    @staticmethod
    def _escuela():
        return Escuela.objects.select_related("edicion_destacada__curso").filter(activa=True).first()

    @staticmethod
    def _residencia(valor):
        """La residencia pedida, o None si es la lista de la formación."""
        if valor in (None, ""):
            return None
        try:
            return get_object_or_404(Residencia, pk=int(valor), escuela__activa=True)
        except (TypeError, ValueError):
            raise ValidationError({"residencia": ["Residencia inválida."]})

    @action(detail=False, methods=["get"], url_path="estado_aviso")
    def estado_aviso(self, request):
        """Si hoy se puede avisar: el panel muestra el motivo en vez del botón,
        así la escuela no se entera recién después de confirmar."""
        residencia = self._residencia(request.query_params.get("residencia"))
        if residencia:
            motivo = residencias.motivo_para_no_avisar(residencia)
        else:
            motivo = services.motivo_para_no_avisar(self._escuela())
        return Response({"puede_avisar": motivo is None, "motivo": motivo or ""})

    @action(detail=False, methods=["post"])
    def avisar(self, request):
        """Avisa por email a las pendientes de una lista (una sola vez a cada una):
        la de la formación, o la de `residencia` si viene."""
        residencia = self._residencia(request.data.get("residencia"))
        if residencia:
            return Response({"avisadas": residencias.avisar(residencia)})
        escuela = self._escuela()
        if escuela is None:
            return Response({"avisadas": 0})
        return Response({"avisadas": services.avisar_apertura(escuela)})
