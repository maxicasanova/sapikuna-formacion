from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import permiso_requerido

from . import pagina
from .datos import DatosEscuelaSerializer
from .models import Escuela

PuedeGestionarOferta = permiso_requerido(
    "cursos.puede_gestionar_oferta", "No tenés permiso para cambiar los datos de la escuela."
)
# Mismo permiso que la página principal: quien edita una, edita la otra.
PuedeEditarPagina = permiso_requerido(
    "cursos.puede_editar_pagina", "No tenés permiso para editar la página pública."
)


def _escuela_activa():
    # TODO multi-escuela: la escuela del usuario.
    escuela = Escuela.objects.filter(activa=True).first()
    if escuela is None:
        raise Http404
    return escuela


class DatosEscuelaView(APIView):
    """GET/PATCH /api/v1/escuela/datos/ — email y WhatsApp de contacto."""

    permission_classes = [PuedeGestionarOferta]

    def get(self, request):
        return Response(DatosEscuelaSerializer(_escuela_activa()).data)

    def patch(self, request):
        entrada = DatosEscuelaSerializer(_escuela_activa(), data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        entrada.save()
        return Response(entrada.data)


class PaginaEscuelaView(APIView):
    """GET/PUT /api/v1/escuela/pagina/ — textos y fotos de "La escuela".
    PUT reemplaza el contenido entero (el formulario manda todo)."""

    permission_classes = [PuedeEditarPagina]

    def get(self, request):
        # contenido_invalido: lo guardado no se pudo leer; el editor avisa antes de pisarlo.
        contenido, valido = pagina.leer(_escuela_activa())
        return Response({"contenido": contenido, "contenido_invalido": not valido})

    def put(self, request):
        escuela = _escuela_activa()
        datos = request.data if isinstance(request.data, dict) else {}
        entrada = pagina.ContenidoEscuelaSerializer(data=datos.get("contenido"), context={"verificar_fotos": True})
        entrada.is_valid(raise_exception=True)
        escuela = pagina.guardar(escuela, entrada.validated_data)
        return Response({"contenido": pagina.contenido_de(escuela)})


class PaginaEscuelaPublicaView(APIView):
    """GET /api/v1/publico/escuelas/{slug}/institucional/ — sin login."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        escuela = get_object_or_404(Escuela, slug=slug, activa=True)
        return Response({"escuela": {"nombre": escuela.nombre}, "contenido": pagina.contenido_de(escuela)})
