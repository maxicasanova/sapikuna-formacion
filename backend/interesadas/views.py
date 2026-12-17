from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from core.http import content_disposition
from escuelas.models import Escuela
from inscripciones.views_panel import PuedeExportar, PuedeGestionar, PuedeVer

from . import services
from .models import Interesada
from .serializers import AnotarseSerializer, InteresadaPanelSerializer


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
            services.anotar(escuela, datos["nombre"], datos["email"], motivo=datos["motivo"])
        return Response({"ok": True}, status=status.HTTP_201_CREATED)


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
        qs = Interesada.objects.all()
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

    @action(detail=False, methods=["get"], url_path="estado_aviso")
    def estado_aviso(self, request):
        """Si hoy se puede avisar: el panel muestra el motivo en vez del botón,
        así la escuela no se entera recién después de confirmar."""
        motivo = services.motivo_para_no_avisar(self._escuela())
        return Response({"puede_avisar": motivo is None, "motivo": motivo or ""})

    @action(detail=False, methods=["post"])
    def avisar(self, request):
        """Avisa por email a todas las pendientes (una sola vez a cada una)."""
        escuela = self._escuela()
        if escuela is None:
            return Response({"avisadas": 0})
        return Response({"avisadas": services.avisar_apertura(escuela)})
