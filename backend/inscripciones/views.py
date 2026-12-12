from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Inscripcion
from .serializers import CrearInscripcionSerializer, InscripcionSerializer
from pagos.services import preparar_checkout

from .services import crear_inscripcion, reintentar_pago


class InscripcionViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Inscripciones de la persona logueada. Las ajenas no existen para ella (404)."""

    serializer_class = InscripcionSerializer

    def get_queryset(self):
        return (
            Inscripcion.objects.filter(alumna=self.request.user)
            .select_related("edicion__curso", "plan")
            .prefetch_related("pagos")
        )

    def create(self, request):
        entrada = CrearInscripcionSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = dict(entrada.validated_data)
        edicion_id = datos.pop("edicion")
        plan_id = datos.pop("plan")
        datos.pop("acepta_terminos")
        inscripcion, pago = crear_inscripcion(alumna=request.user, edicion_id=edicion_id, plan_id=plan_id, datos=datos)
        # Fuera de la transacción: si Mercado Pago no responde, la inscripción
        # igual queda creada y la alumna puede reintentar el pago.
        if pago is not None:
            preparar_checkout(pago)
        inscripcion = self.get_queryset().get(pk=inscripcion.pk)
        return Response(InscripcionSerializer(inscripcion).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def mias(self, request):
        return Response(InscripcionSerializer(self.get_queryset(), many=True).data)

    @action(detail=True, methods=["post"])
    def reintentar_pago(self, request, pk=None):
        inscripcion = self.get_object()
        reintentar_pago(inscripcion)
        inscripcion = self.get_queryset().get(pk=inscripcion.pk)
        return Response(InscripcionSerializer(inscripcion).data)
