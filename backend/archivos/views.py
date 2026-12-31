from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.http import content_disposition
from core.permissions import permiso_requerido

from . import services
from .models import Archivo

PuedeEditarPagina = permiso_requerido("cursos.puede_editar_pagina", "No tenés permiso para editar la página pública.")
PuedeGestionarCampus = permiso_requerido("campus.puede_gestionar_campus", "No tenés permiso para gestionar clases y material.")


def datos_de(archivo):
    return {
        "id": str(archivo.id),
        "nombre": archivo.nombre,
        "content_type": archivo.content_type,
        "tamanio_bytes": archivo.tamanio_bytes,
        "url": archivo.url_publica,
    }


def servir(archivo, *, publico):
    """Respuesta con el archivo. Nunca se sirve desde disco sin pasar por acá."""
    try:
        contenido = archivo.archivo.open("rb")
    except FileNotFoundError:
        raise Http404
    respuesta = FileResponse(contenido, content_type=archivo.content_type)
    respuesta["Content-Disposition"] = content_disposition("inline", archivo.nombre)
    if archivo.content_type != "application/pdf":
        # Al visor de PDF del navegador lo bloquea `sandbox`; los PDF no ejecutan
        # nada en el dominio de la plataforma igual (el visor corre aparte).
        respuesta["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'"
    respuesta["X-Content-Type-Options"] = "nosniff"
    # Una foto nunca cambia (cada subida tiene su propio id); el material es privado.
    respuesta["Cache-Control"] = "public, max-age=31536000, immutable" if publico else "private, no-store"
    return respuesta


class _Subida(APIView):
    parser_classes = [MultiPartParser]
    funcion = None

    def post(self, request):
        archivo = type(self).funcion(request.FILES.get("archivo"), request.user)
        return Response(datos_de(archivo), status=status.HTTP_201_CREATED)


class SubirFotoView(_Subida):
    """POST /escuela/archivos/fotos/ (multipart, campo `archivo`)."""

    permission_classes = [PuedeEditarPagina]
    funcion = staticmethod(services.subir_foto)


class SubirMaterialView(_Subida):
    """POST /escuela/archivos/material/ (multipart, campo `archivo`)."""

    permission_classes = [PuedeGestionarCampus]
    funcion = staticmethod(services.subir_material)


class FotoPublicaView(APIView):
    """GET /publico/fotos/{id}/ — fotos de la página principal, sin login."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, archivo_id):
        archivo = get_object_or_404(Archivo, pk=archivo_id, tipo=Archivo.Tipo.FOTO)
        return servir(archivo, publico=True)
