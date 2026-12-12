from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.exceptions import ErrorDeNegocio
from core.http import content_disposition
from core.pagination import StandardPagination
from core.permissions import permiso_requerido
from cursos.models import Edicion

from . import panel
from .models import Inscripcion
from .serializers_panel import InscripcionPanelSerializer

PuedeVer = permiso_requerido(
    "inscripciones.puede_ver_inscripciones", "No tenés permiso para ver las inscripciones."
)
PuedeExportar = permiso_requerido(
    "inscripciones.puede_exportar_inscripciones", "No tenés permiso para exportar las inscripciones."
)
PuedeGestionar = permiso_requerido(
    "inscripciones.puede_gestionar_inscripciones", "No tenés permiso para gestionar las inscripciones."
)


class InscripcionPanelViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Panel de la escuela. Ver es la base; exportar y gestionar exigen además
    su propio permiso (cada acción pide los dos)."""

    serializer_class = InscripcionPanelSerializer
    pagination_class = StandardPagination

    def get_permissions(self):
        clases = [PuedeVer]
        if self.action == "exportar":
            clases.append(PuedeExportar)
        elif self.action in ("ofrecer_lugar", "cancelar"):
            clases.append(PuedeGestionar)
        return [c() for c in clases]

    def get_queryset(self):
        qs = Inscripcion.objects.select_related(
            "alumna", "edicion__curso", "plan", "cancelada_por"
        ).prefetch_related("pagos")
        params = self.request.query_params
        if params.get("edicion"):
            qs = qs.filter(edicion_id=params["edicion"])
        if params.get("estado"):
            qs = qs.filter(estado=params["estado"])
        busqueda = (params.get("search") or "").strip()
        if busqueda:
            qs = qs.filter(
                Q(alumna__first_name__icontains=busqueda)
                | Q(alumna__last_name__icontains=busqueda)
                | Q(alumna__email__icontains=busqueda)
                | Q(documento__icontains=busqueda)
            )
        return qs

    def _edicion_requerida(self):
        edicion_id = self.request.query_params.get("edicion")
        if not edicion_id or not edicion_id.isdigit():
            raise ErrorDeNegocio("Indicá la cohorte (?edicion=).", code="edicion_requerida", status_code=400)
        return get_object_or_404(Edicion.objects.select_related("curso"), pk=edicion_id)

    def list(self, request, *args, **kwargs):
        estado = request.query_params.get("estado")
        if estado and estado not in Inscripcion.Estado.values:
            raise ErrorDeNegocio("Estado inválido.", code="estado_invalido", status_code=400)
        edicion = request.query_params.get("edicion")
        if edicion and not edicion.isdigit():
            raise ErrorDeNegocio("Cohorte inválida.", code="edicion_invalida", status_code=400)
        return super().list(request, *args, **kwargs)

    @action(detail=False, methods=["get"])
    def resumen(self, request):
        return Response(panel.resumen_edicion(self._edicion_requerida()))

    @action(detail=False, methods=["get"])
    def exportar(self, request):
        edicion = self._edicion_requerida()
        contenido = panel.exportar_csv(self.get_queryset().order_by("created_at"))
        respuesta = HttpResponse(contenido, content_type="text/csv; charset=utf-8")
        nombre = f"inscripciones-{edicion.slug}-{timezone.localdate():%Y%m%d}.csv"
        respuesta["Content-Disposition"] = content_disposition("attachment", nombre)
        return respuesta

    @action(detail=True, methods=["post"])
    def ofrecer_lugar(self, request, pk=None):
        inscripcion = panel.ofrecer_lugar(self.get_object())
        return Response(self.get_serializer(self.get_queryset().get(pk=inscripcion.pk)).data)

    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        inscripcion = panel.cancelar_inscripcion(self.get_object(), usuario=request.user)
        return Response(self.get_serializer(self.get_queryset().get(pk=inscripcion.pk)).data)
