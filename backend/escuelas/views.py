from django.http import Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import permiso_requerido

from .datos import DatosEscuelaSerializer
from .models import Escuela

PuedeGestionarOferta = permiso_requerido(
    "cursos.puede_gestionar_oferta", "No tenés permiso para cambiar los datos de la escuela."
)


class DatosEscuelaView(APIView):
    """GET/PATCH /api/v1/escuela/datos/ — email y WhatsApp de contacto.
    TODO multi-escuela: la escuela del usuario."""

    permission_classes = [PuedeGestionarOferta]

    def _escuela(self):
        escuela = Escuela.objects.filter(activa=True).first()
        if escuela is None:
            raise Http404
        return escuela

    def get(self, request):
        return Response(DatosEscuelaSerializer(self._escuela()).data)

    def patch(self, request):
        entrada = DatosEscuelaSerializer(self._escuela(), data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        entrada.save()
        return Response(entrada.data)
