"""Página institucional de la escuela ("La escuela"): historia, objetivos,
líneas de acción, recorrido y galería de fotos.

Mismas reglas que la página de un curso (cursos/pagina.py): forma fija,
largos acotados, fotos subidas a la plataforma o links https.
"""

import logging

from django.db import transaction
from rest_framework import serializers

from cursos.pagina import _Forma, _LinkFoto, _lista, _Modalidad, _texto

from .models import Escuela

logger = logging.getLogger(__name__)


class _Historia(_Forma):
    titulo = _texto(150)
    parrafos = _lista(serializers.CharField(max_length=1500), 10)


class _Objetivos(_Forma):
    titulo = _texto(150)
    items = _lista(serializers.CharField(max_length=500), 10)


class _Hito(_Forma):
    anio = _texto(20)
    titulo = _texto(150)
    texto = _texto(600)


class _Trayectoria(_Forma):
    titulo = _texto(150)
    hitos = _lista(_Hito(), 40)


class _FotoGaleria(_Forma):
    foto = _LinkFoto()
    alt = _texto(200)


class _Galeria(_Forma):
    titulo = _texto(150)
    fotos = _lista(_FotoGaleria(), 24)


class ContenidoEscuelaSerializer(_Forma):
    titulo = _texto(150)
    bajada = _texto(500)
    foto_portada = _LinkFoto()
    foto_portada_alt = _texto(200)
    historia = _Historia(required=False)
    objetivos = _Objetivos(required=False)
    lineas = _Modalidad(required=False)  # título, intro e items {titulo, texto}
    trayectoria = _Trayectoria(required=False)
    galeria = _Galeria(required=False)


def _vacio():
    s = ContenidoEscuelaSerializer(data={})
    s.is_valid(raise_exception=True)
    return s.validated_data


def contenido_de(escuela):
    entrada = ContenidoEscuelaSerializer(data=escuela.pagina_institucional or {})
    if entrada.is_valid():
        return entrada.validated_data
    logger.error("La página institucional de la escuela %s tiene contenido inválido: %s", escuela.pk, entrada.errors)
    return _vacio()


def guardar(escuela, contenido):
    """Reemplaza el contenido completo (ya validado)."""
    with transaction.atomic():
        bloqueada = Escuela.objects.select_for_update().get(pk=escuela.pk)
        bloqueada.pagina_institucional = contenido
        bloqueada.save(update_fields=["pagina_institucional"])
    return bloqueada
