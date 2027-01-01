"""Subida y limpieza de archivos (fotos de la página y material de los módulos).

- Fotos: se abren con Pillow limitado a JPEG/PNG/WEBP, se achican y se vuelven
  a codificar. Eso descarta cualquier contenido escondido y los metadatos
  (por ejemplo la ubicación GPS de una foto de celular).
- Material: PDF (se guarda tal cual, chequeando la firma real del archivo) o
  imagen (mismo tratamiento que las fotos).
- Los archivos que no usa nadie se borran solos al día siguiente
  (limpiar_huerfanos, tarea diaria).
"""

import io
import json
import logging
import os
import re
import warnings
from datetime import timedelta

from django.core.files.base import ContentFile
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone
from PIL import Image, ImageOps

from core.exceptions import ErrorDeNegocio

from .models import Archivo

logger = logging.getLogger(__name__)

MB = 1024 * 1024
TAMANIO_MAXIMO = {Archivo.Tipo.FOTO: 15 * MB, Archivo.Tipo.MATERIAL: 30 * MB, Archivo.Tipo.ENTREGA: 15 * MB}
LADO_MAXIMO = {Archivo.Tipo.FOTO: 2400, Archivo.Tipo.MATERIAL: 3000, Archivo.Tipo.ENTREGA: 2400}
# Corta "bombas" de descompresión. Un JPEG se decodifica directamente achicado
# (draft), así que admite las fotos de 48, 50 y 64 MP de los celulares.
PIXELES_MAXIMOS = {"JPEG": 65_000_000}
PIXELES_MAXIMOS_OTROS = 40_000_000
FORMATOS_IMAGEN = ["JPEG", "PNG", "WEBP"]
HORAS_DE_GRACIA = 24

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _error(mensaje, code):
    return ErrorDeNegocio(mensaje, code=code, status_code=400)


def _nombre_limpio(nombre):
    nombre = os.path.basename((nombre or "").replace("\\", "/"))
    nombre = _CONTROL.sub("", nombre).strip()
    return (nombre or "archivo")[:200]


def _leer(subido, tipo):
    if subido is None:
        raise _error("Elegí un archivo.", "archivo_requerido")
    if subido.size > TAMANIO_MAXIMO[tipo]:
        limite = TAMANIO_MAXIMO[tipo] // MB
        raise _error(f"El archivo pesa más de {limite} MB.", "archivo_muy_grande")
    datos = subido.read(TAMANIO_MAXIMO[tipo] + 1)
    if len(datos) > TAMANIO_MAXIMO[tipo]:
        raise _error("El archivo es demasiado grande.", "archivo_muy_grande")
    if not datos:
        raise _error("El archivo está vacío.", "archivo_vacio")
    return datos


def _procesar_imagen(datos, lado_maximo):
    """Devuelve (bytes, content_type) de la imagen ya achicada y sin metadatos."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            imagen = Image.open(io.BytesIO(datos), formats=FORMATOS_IMAGEN)
            if imagen.width * imagen.height > PIXELES_MAXIMOS.get(imagen.format, PIXELES_MAXIMOS_OTROS):
                raise _error("La imagen es demasiado grande.", "imagen_muy_grande")
            # En JPEG decodifica directamente a una escala menor (menos memoria).
            imagen.draft("RGB", (lado_maximo, lado_maximo))
            imagen.load()
            imagen.thumbnail((lado_maximo, lado_maximo))
            imagen = ImageOps.exif_transpose(imagen)
            con_transparencia = imagen.mode in ("RGBA", "LA", "PA") or (
                imagen.mode == "P" and "transparency" in imagen.info
            )
            salida = io.BytesIO()
            if con_transparencia:
                imagen.convert("RGBA").save(salida, format="PNG", optimize=True)
                return salida.getvalue(), "image/png"
            imagen.convert("RGB").save(salida, format="JPEG", quality=85, optimize=True, progressive=True)
            return salida.getvalue(), "image/jpeg"
    except ErrorDeNegocio:
        raise
    except (Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise _error("La imagen es demasiado grande.", "imagen_muy_grande")
    except Exception:
        raise _error("No pudimos leer la imagen. Usá una foto JPG o PNG.", "imagen_invalida")


def _con_extension(nombre, content_type):
    base = os.path.splitext(_nombre_limpio(nombre))[0]
    return f"{base[:190]}{Archivo.EXTENSIONES[content_type]}"


def _guardar(tipo, datos, content_type, nombre, usuario):
    archivo = Archivo(
        tipo=tipo,
        nombre=_nombre_limpio(nombre),
        content_type=content_type,
        tamanio_bytes=len(datos),
        subido_por=usuario,
    )
    archivo.archivo.save("x", ContentFile(datos), save=False)
    try:
        archivo.save()
    except Exception:
        archivo.archivo.storage.delete(archivo.archivo.name)
        raise
    return archivo


def subir_foto(subido, usuario):
    datos = _leer(subido, Archivo.Tipo.FOTO)
    contenido, content_type = _procesar_imagen(datos, LADO_MAXIMO[Archivo.Tipo.FOTO])
    return _guardar(Archivo.Tipo.FOTO, contenido, content_type, _con_extension(subido.name, content_type), usuario)


def _subir_documento(subido, usuario, tipo):
    """PDF (tal cual, con la firma verificada) o imagen (recodificada)."""
    datos = _leer(subido, tipo)
    if datos.startswith(b"%PDF-"):
        nombre = _nombre_limpio(subido.name)
        if not nombre.lower().endswith(".pdf"):
            nombre = f"{nombre}.pdf"[:200]
        return _guardar(tipo, datos, "application/pdf", nombre, usuario)
    try:
        contenido, content_type = _procesar_imagen(datos, LADO_MAXIMO[tipo])
    except ErrorDeNegocio as error:
        if error.get_codes() == "imagen_invalida":
            raise _error("Formato no permitido: subí un PDF, JPG o PNG.", "formato_no_permitido")
        raise
    return _guardar(tipo, contenido, content_type, _con_extension(subido.name, content_type), usuario)


def subir_material(subido, usuario):
    return _subir_documento(subido, usuario, Archivo.Tipo.MATERIAL)


def subir_archivo_de_entrega(subido, usuario):
    return _subir_documento(subido, usuario, Archivo.Tipo.ENTREGA)


def _borrar(archivo):
    nombre = archivo.archivo.name
    storage = archivo.archivo.storage
    archivo.delete()
    # El archivo del disco se borra recién cuando la base confirmó el cambio.
    transaction.on_commit(lambda: storage.delete(nombre))


def limpiar_huerfanos(ahora=None):
    """Borra los archivos que no usa nada (fotos que ya no están en ninguna
    página, material sin su ficha) y tienen más de un día. El día de gracia
    cubre lo que se subió y todavía no se guardó en el formulario."""
    from cursos.models import PaginaCurso
    from escuelas.models import Escuela

    limite = (ahora or timezone.now()) - timedelta(hours=HORAS_DE_GRACIA)

    def en_alguna_pagina(archivo):
        # Se relee justo antes de borrar: una página guardada recién no pierde su foto.
        paginas = list(PaginaCurso.objects.values_list("contenido", flat=True)) + list(
            Escuela.objects.values_list("pagina_institucional", flat=True)
        )
        return any(str(archivo.id) in json.dumps(c) for c in paginas)

    borrados = 0
    viejos = Archivo.objects.filter(created_at__lt=limite)
    candidatos = list(viejos.filter(tipo=Archivo.Tipo.FOTO)) + list(
        # Material sin ficha ni en "Mi formación" ni en un taller.
        viejos.filter(tipo=Archivo.Tipo.MATERIAL, material__isnull=True, material_taller__isnull=True)
    ) + list(
        # Lo que una alumna subió y no llegó a entregar, o reemplazó.
        viejos.filter(tipo=Archivo.Tipo.ENTREGA, de_entrega__isnull=True)
    )
    for archivo in candidatos:
        if archivo.tipo == Archivo.Tipo.FOTO and en_alguna_pagina(archivo):
            continue
        try:
            with transaction.atomic():
                _borrar(archivo)
            borrados += 1
        except (ProtectedError, IntegrityError):
            pass  # lo acaban de usar (en un material o una entrega): queda
    if borrados:
        logger.info("Se borraron %s archivos sin uso.", borrados)
    return borrados
