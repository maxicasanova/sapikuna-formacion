"""Página institucional de la escuela ("La escuela"): historia, objetivos,
líneas de acción, recorrido y galería de fotos.

Mismas reglas que la página de un curso (cursos/pagina.py): forma fija,
largos acotados, fotos subidas a la plataforma o links https.
"""

import logging

from django.db import transaction
from rest_framework import serializers

from core.youtube import id_de_youtube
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


class _FotosGaleria(serializers.ListField):
    """Descarta las fotos que quedaron sin imagen (renglones agregados y no completados)."""

    def to_internal_value(self, data):
        if isinstance(data, list):
            data = [f for f in data if not (isinstance(f, dict) and not str(f.get("foto") or "").strip())]
        return super().to_internal_value(data)


class _LinkYoutube(serializers.CharField):
    """Guarda siempre https://youtu.be/<id>: ningún otro dominio llega a la página."""

    def to_internal_value(self, data):
        video = id_de_youtube(super().to_internal_value(data))
        if video is None:
            raise serializers.ValidationError("Pegá un link de un video de YouTube.")
        return f"https://youtu.be/{video}"


class _VideoGaleria(_Forma):
    link = _LinkYoutube(max_length=300)
    titulo = _texto(150)


class _VideosGaleria(serializers.ListField):
    """Descarta los renglones agregados y no completados."""

    def to_internal_value(self, data):
        if isinstance(data, list):
            data = [v for v in data if not (isinstance(v, dict) and not str(v.get("link") or "").strip())]
        return super().to_internal_value(data)


class _Galeria(_Forma):
    titulo = _texto(150)
    fotos = _FotosGaleria(child=_FotoGaleria(), required=False, default=list, max_length=24)
    videos = _VideosGaleria(child=_VideoGaleria(), required=False, default=list, max_length=12)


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


def leer(escuela):
    """(contenido, es_valido). Contenido que ya no respeta la forma (cambió un
    límite, o se tocó a mano) se devuelve vacío y queda el aviso."""
    entrada = ContenidoEscuelaSerializer(data=escuela.pagina_institucional or {})
    if entrada.is_valid():
        return entrada.validated_data, True
    logger.error("La página institucional de la escuela %s tiene contenido inválido: %s", escuela.pk, entrada.errors)
    return _vacio(), False


def contenido_de(escuela):
    return leer(escuela)[0]


def guardar(escuela, contenido):
    """Reemplaza el contenido completo (ya validado)."""
    with transaction.atomic():
        bloqueada = Escuela.objects.select_for_update().get(pk=escuela.pk)
        bloqueada.pagina_institucional = contenido
        bloqueada.save(update_fields=["pagina_institucional"])
    return bloqueada
