"""Página pública de un curso (textos y fotos) y cohorte destacada de la escuela.

El contenido se guarda como JSON en PaginaCurso, pero siempre pasa por
ContenidoPaginaSerializer: forma fija, largos acotados y links solo https.
Las secciones vacías no se muestran en la página.
"""

import logging
import re

from django.db import transaction
from rest_framework import serializers

from core.exceptions import ErrorDeNegocio
from escuelas.datos import link_instagram, link_whatsapp
from escuelas.models import Escuela

from .models import Edicion, PaginaCurso


def _texto(max_length, **extra):
    return serializers.CharField(max_length=max_length, required=False, allow_blank=True, default="", **extra)


_FOTO_SUBIDA = re.compile(r"^/api/v1/publico/fotos/([0-9a-f-]{36})/$")


class _LinkFoto(serializers.CharField):
    """Una foto subida a la plataforma (/api/v1/publico/fotos/<id>/) o un link https."""

    def __init__(self, **kwargs):
        super().__init__(max_length=500, required=False, allow_blank=True, default="", **kwargs)

    def to_internal_value(self, data):
        valor = super().to_internal_value(data).strip()
        subida = _FOTO_SUBIDA.match(valor)
        if subida:
            from archivos.models import Archivo

            # Solo al guardar: al leer, una foto que falta no debe vaciar toda la página.
            if self.context.get("verificar_fotos") and not Archivo.objects.filter(
                pk=subida.group(1), tipo=Archivo.Tipo.FOTO
            ).exists():
                raise serializers.ValidationError("Esa foto ya no está. Volvé a subirla.")
            return valor
        if valor and not valor.startswith("https://"):
            raise serializers.ValidationError("Usá un link que empiece con https://")
        return valor


class _Forma(serializers.Serializer):
    """Completa las subsecciones que faltan para devolver siempre la forma entera."""

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError("Formato inválido.")
        data = dict(data)
        for nombre, campo in self.fields.items():
            if isinstance(campo, serializers.Serializer) and data.get(nombre) is None:
                data[nombre] = {}
        return super().to_internal_value(data)


class _ListaSinVacios(serializers.ListField):
    """Descarta renglones vacíos (líneas en blanco del formulario) antes de validar."""

    def to_internal_value(self, data):
        if isinstance(data, list):
            data = [x.strip() if isinstance(x, str) else x for x in data]
            data = [x for x in data if x != ""]
        return super().to_internal_value(data)


def _lista(hijo, max_length):
    return _ListaSinVacios(child=hijo, required=False, default=list, max_length=max_length)


class _TituloTexto(_Forma):
    titulo = _texto(120)
    texto = _texto(600)


class _Bloque(_Forma):
    etiqueta = _texto(60)
    titulo = _texto(150)
    temas = _lista(serializers.CharField(max_length=300), 20)


class _Seccion(_Forma):
    titulo = _texto(150)
    intro = _texto(1000)


class _Modalidad(_Seccion):
    items = _lista(_TituloTexto(), 8)


class _Programa(_Seccion):
    bloques = _lista(_Bloque(), 12)


class _Direccion(_Forma):
    etiqueta = _texto(60)
    nombre = _texto(150)
    parrafos = _lista(serializers.CharField(max_length=1500), 8)
    cita = _texto(1000)
    distinciones = _lista(serializers.CharField(max_length=300), 16)
    foto = _LinkFoto()
    foto_alt = _texto(200)


class _Valores(_Seccion):
    requisitos = _texto(1000)


class ContenidoPaginaSerializer(_Forma):
    etiqueta = _texto(60)
    chips = _lista(serializers.CharField(max_length=60), 6)
    foto_portada = _LinkFoto()
    foto_portada_alt = _texto(200)
    credenciales = _lista(_TituloTexto(), 8)
    modalidad = _Modalidad(required=False)
    programa = _Programa(required=False)
    direccion = _Direccion(required=False)
    valores = _Valores(required=False)
    cierre = _TituloTexto(required=False)


logger = logging.getLogger(__name__)


def _vacio():
    s = ContenidoPaginaSerializer(data={})
    s.is_valid(raise_exception=True)
    return s.validated_data


def contenido_de(curso):
    pagina = PaginaCurso.objects.filter(curso=curso).first()
    if pagina is None:
        return _vacio()
    entrada = ContenidoPaginaSerializer(data=pagina.contenido or {})
    if entrada.is_valid():
        return entrada.validated_data
    # Contenido que ya no respeta la forma (cambió un límite, o se tocó a mano):
    # la página se muestra vacía y queda el aviso para corregirlo.
    logger.error("La página del curso %s tiene contenido inválido: %s", curso.pk, entrada.errors)
    return _vacio()


def guardar_pagina(curso, contenido, usuario):
    """Reemplaza el contenido completo (ya validado)."""
    with transaction.atomic():
        pagina, _ = PaginaCurso.objects.select_for_update().get_or_create(curso=curso)
        pagina.contenido = contenido
        pagina.actualizado_por = usuario
        pagina.save()
    return pagina


def destacar_edicion(edicion):
    """La cohorte pasa a ser la que muestra la página principal de su escuela."""
    if not edicion.curso.publicado:
        raise ErrorDeNegocio(
            "Publicá el curso antes de mostrar esta cohorte en la página principal.", code="curso_no_publicado"
        )
    escuela = edicion.curso.escuela
    Escuela.objects.filter(pk=escuela.pk).update(edicion_destacada=edicion)
    return edicion


def portada(escuela):
    """Lo que necesita la página principal: cohorte destacada (si es pública) y textos de su curso."""
    from interesadas.residencias import visibles

    edicion = None
    if escuela.edicion_destacada_id:
        edicion = (
            Edicion.objects.select_related("curso")
            .filter(pk=escuela.edicion_destacada_id, curso__publicado=True, curso__escuela=escuela)
            .first()
        )
    return {
        "escuela": {
            "nombre": escuela.nombre,
            "email_contacto": escuela.email_contacto,
            "whatsapp": escuela.whatsapp,
            "whatsapp_link": link_whatsapp(escuela.whatsapp),
            "instagram_formacion": link_instagram(escuela.instagram_formacion),
            "instagram_taller": link_instagram(escuela.instagram_taller),
            "tema": escuela.tema,
            # El menú muestra "Residencias" solo si hay alguna publicada.
            "hay_residencias": visibles(escuela).exists(),
        },
        "edicion_destacada": edicion.slug if edicion else None,
        "pagina": contenido_de(edicion.curso) if edicion else _vacio(),
    }
