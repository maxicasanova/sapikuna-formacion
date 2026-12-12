from django.db.models import Exists, OuterRef
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from core.exceptions import ErrorDeNegocio
from core.permissions import permiso_requerido

from . import oferta
from inscripciones.models import Inscripcion

from .models import Curso, Edicion, PlanPago
from .serializers_escuela import CursoEscuelaSerializer, EdicionEscuelaSerializer, PlanEscuelaSerializer

PuedeGestionarOferta = permiso_requerido(
    "cursos.puede_gestionar_oferta", "No tenés permiso para configurar cursos, cohortes ni precios."
)


def _entero(valor, code, mensaje):
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ErrorDeNegocio(mensaje, code=code, status_code=400)


class _Base(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """Sin borrado: lo que tuvo inscripciones se desactiva o se cierra, nunca se borra.

    `create` y `update` pasan siempre por los servicios de cursos/oferta.py (que
    validan con full_clean y aplican las protecciones): no mezclar con
    CreateModelMixin, que guardaría directo con el serializer.
    """

    permission_classes = [PuedeGestionarOferta]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "head", "options"]

    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        instancia = self.get_object()
        entrada = self.get_serializer(instancia, data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        guardada = self.actualizar(instancia, entrada.validated_data)
        return Response(self.get_serializer(guardada).data)

    def create(self, request, *args, **kwargs):
        entrada = self.get_serializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        creada = self.crear(entrada.validated_data)
        return Response(self.get_serializer(creada).data, status=status.HTTP_201_CREATED)


class CursoEscuelaViewSet(_Base):
    serializer_class = CursoEscuelaSerializer
    queryset = Curso.objects.all()
    http_method_names = ["get", "patch", "head", "options"]

    def actualizar(self, curso, datos):
        return oferta.actualizar_curso(curso, datos)


class EdicionEscuelaViewSet(_Base):
    serializer_class = EdicionEscuelaSerializer

    def get_queryset(self):
        # TODO multi-escuela: filtrar por la escuela del usuario cuando haya más de una.
        qs = Edicion.objects.select_related("curso").annotate(
            con_inscripciones=Exists(Inscripcion.objects.filter(edicion=OuterRef("pk")))
        )
        curso = self.request.query_params.get("curso")
        if self.action == "list" and curso:
            qs = qs.filter(curso_id=_entero(curso, "curso_invalido", "Curso inválido."))
        return qs

    def crear(self, datos):
        return oferta.crear_edicion(datos)

    def actualizar(self, edicion, datos):
        return oferta.actualizar_edicion(edicion, datos)


class PlanEscuelaViewSet(_Base):
    serializer_class = PlanEscuelaSerializer

    def get_queryset(self):
        qs = PlanPago.objects.select_related("edicion").annotate(
            con_inscripciones=Exists(Inscripcion.objects.filter(plan=OuterRef("pk")))
        )
        edicion = self.request.query_params.get("edicion")
        if self.action == "list" and edicion:
            qs = qs.filter(edicion_id=_entero(edicion, "edicion_invalida", "Cohorte inválida."))
        return qs

    def crear(self, datos):
        return oferta.crear_plan(datos)

    def actualizar(self, plan, datos):
        return oferta.actualizar_plan(plan, datos)
