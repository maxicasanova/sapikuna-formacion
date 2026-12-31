from django.http import Http404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from archivos.views import servir
from core.exceptions import ErrorDeNegocio
from core.permissions import permiso_requerido

from . import services
from .models import Clase, Material, Modulo
from .serializers import (
    ClaseAlumnaSerializer,
    ClaseEscuelaSerializer,
    EdicionCampusSerializer,
    MaterialEscuelaSerializer,
    ModuloEscuelaSerializer,
    modulo_para_alumna,
)

PuedeGestionarCampus = permiso_requerido(
    "campus.puede_gestionar_campus", "No tenés permiso para gestionar clases ni material."
)


def _entero(valor, code, mensaje):
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ErrorDeNegocio(mensaje, code=code, status_code=400)


def _avisar(request, por_defecto):
    valor = request.query_params.get("avisar")
    if valor is None:
        return por_defecto
    return valor.lower() in ("1", "true", "si", "sí")


class _BaseEscuela(viewsets.ModelViewSet):
    permission_classes = [PuedeGestionarCampus]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filtro = None  # (parámetro, campo)

    def get_queryset(self):
        qs = self.modelo.objects.all()
        parametro, campo = self.filtro
        valor = self.request.query_params.get(parametro)
        if self.action == "list" and valor:
            qs = qs.filter(**{campo: _entero(valor, f"{parametro}_invalido", "Filtro inválido.")})
        return qs


class ModuloEscuelaViewSet(_BaseEscuela):
    """Borrar un módulo borra su material y sus actividades; sus clases quedan
    sin módulo. Con entregas de alumnas no se borra."""

    modelo = Modulo
    serializer_class = ModuloEscuelaSerializer
    filtro = ("edicion", "edicion_id")

    def perform_update(self, serializer):
        services.modulo_guardado(serializer.save())

    def perform_destroy(self, modulo):
        services.borrar_modulo(modulo)


class MaterialEscuelaViewSet(_BaseEscuela):
    """Un archivo que deja de usarse (material borrado o reemplazado) lo borra
    la limpieza diaria (archivos.services.limpiar_huerfanos)."""

    modelo = Material
    serializer_class = MaterialEscuelaSerializer
    filtro = ("modulo", "modulo_id")

    @action(detail=True, methods=["get"])
    def archivo(self, request, pk=None):
        """GET /escuela/campus/materiales/{id}/archivo/ — para revisarlo desde el panel."""
        material = self.get_object()
        if not material.archivo_id:
            raise Http404
        return servir(material.archivo, publico=False)

    def get_queryset(self):
        qs = super().get_queryset().select_related("archivo")
        edicion = self.request.query_params.get("edicion")
        if self.action == "list" and edicion:
            qs = qs.filter(modulo__edicion_id=_entero(edicion, "edicion_invalido", "Filtro inválido."))
        return qs


class ClaseEscuelaViewSet(_BaseEscuela):
    """Las clases no se borran: se suspenden (cancelada) y se avisa.

    ?avisar=false en PATCH evita el email (por ejemplo, para corregir un error
    de tipeo en el título). Al crear no se avisa salvo ?avisar=true.
    """

    modelo = Clase
    serializer_class = ClaseEscuelaSerializer
    filtro = ("edicion", "edicion_id")
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        return super().get_queryset().select_related("modulo")

    def create(self, request, *args, **kwargs):
        entrada = self.get_serializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        clase = services.crear_clase(entrada.validated_data, avisar=_avisar(request, False))
        return Response(self.get_serializer(clase).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, *args, **kwargs):
        clase = self.get_object()
        entrada = self.get_serializer(clase, data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        clase, enviados = services.actualizar_clase(clase, entrada.validated_data, avisar=_avisar(request, True))
        return Response({**self.get_serializer(clase).data, "avisos_enviados": enviados})


class EdicionesCampusView(APIView):
    """GET /api/v1/escuela/campus/ediciones/ — cohortes para elegir en el panel
    (también las pasadas: sus alumnas siguen viendo grabaciones y material).
    TODO multi-escuela: filtrar por la escuela del usuario."""

    permission_classes = [PuedeGestionarCampus]

    def get(self, request):
        from cursos.models import Edicion

        ediciones = Edicion.objects.select_related("curso").order_by("-fecha_inicio", "-id")
        return Response(EdicionCampusSerializer(ediciones, many=True).data)


class MiFormacionView(APIView):
    """GET /api/v1/campus/ediciones/{id}/ — solo para inscriptas confirmadas
    (con o sin cuotas vencidas: decisión de la escuela)."""

    def get(self, request, edicion_id):
        edicion, modulos, clases, hoy = services.mi_formacion(request.user, edicion_id)
        return Response(
            {
                "edicion": {
                    "id": edicion.id,
                    "nombre": edicion.nombre,
                    "curso": edicion.curso.nombre,
                    "fecha_inicio": edicion.fecha_inicio,
                    "fecha_fin": edicion.fecha_fin,
                    "lugar_presencial": edicion.lugar_presencial,
                    "link_whatsapp": edicion.link_whatsapp,
                },
                "clases": ClaseAlumnaSerializer(clases, many=True).data,
                "modulos": [modulo_para_alumna(m, hoy) for m in modulos],
            }
        )


class MaterialArchivoAlumnaView(APIView):
    """GET /campus/materiales/{id}/archivo/ — descarga para inscriptas confirmadas."""

    def get(self, request, material_id):
        material = services.material_para_alumna(request.user, material_id)
        return servir(material.archivo, publico=False)
