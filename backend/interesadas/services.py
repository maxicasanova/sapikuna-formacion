"""Lista de interesadas: anotarse desde la página y avisarles cuando abre la inscripción."""

import csv
import io
import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.template.loader import render_to_string
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email
from cursos.serializers import inscripcion_abierta_ahora

from .models import Interesada

logger = logging.getLogger(__name__)


MAXIMO_POR_DIA = 200


def anotar(escuela, nombre, email, ahora=None, motivo=Interesada.Motivo.APERTURA, residencia=None):
    """Anota en la lista de la formación o, si viene `residencia`, en la de esa residencia. Anota o actualiza el nombre de quien ya estaba esperando. Nunca dice si
    el email ya estaba (la respuesta pública es siempre la misma).

    Tope global por día: muchas más anotaciones que las que tiene la escuela en
    un año suenan a abuso (alguien anotando emails ajenos). Se dejan de guardar
    y se avisa por la alerta de errores."""
    email = email.strip().lower()
    ahora = ahora or timezone.now()
    recientes = Interesada.objects.filter(escuela=escuela, created_at__gte=ahora - timedelta(days=1)).count()
    if recientes >= MAXIMO_POR_DIA:
        logger.error("Lista de interesadas: más de %s anotaciones en 24 h (posible abuso).", MAXIMO_POR_DIA)
        return None
    edicion = None if residencia else escuela.edicion_destacada
    pendientes = Interesada.objects.filter(escuela=escuela, email=email, avisada_en__isnull=True, residencia=residencia)
    pendiente = pendientes.first()
    if pendiente:
        pendiente.nombre = nombre
        pendiente.edicion = edicion
        # Si ahora pidió información, se amplía su OK; nunca se achica.
        if motivo == Interesada.Motivo.INFORMACION:
            pendiente.motivo = motivo
        pendiente.save(update_fields=["nombre", "edicion", "motivo"])
        return pendiente
    try:
        with transaction.atomic():
            return Interesada.objects.create(
                escuela=escuela, edicion=edicion, residencia=residencia, nombre=nombre, email=email, motivo=motivo
            )
    except IntegrityError:  # dos envíos a la vez del mismo email
        existente = pendientes.all().first()
        if existente and motivo == Interesada.Motivo.INFORMACION and existente.motivo != motivo:
            Interesada.objects.filter(pk=existente.pk).update(motivo=motivo)
        return existente


MOTIVO_INSCRIPCION_CERRADA = "Para avisar, la cohorte de la página principal tiene que tener la inscripción abierta."


def motivo_para_no_avisar(escuela, ahora=None):
    """None si hoy se puede avisar; si no, el motivo para mostrar en el panel
    (antes de que la escuela confirme) y para el 409 de `avisar_apertura`."""
    ahora = ahora or timezone.now()
    edicion = escuela.edicion_destacada if escuela else None
    if edicion is None or not edicion.curso.publicado or not inscripcion_abierta_ahora(edicion, ahora):
        return MOTIVO_INSCRIPCION_CERRADA
    return None


def avisar_apertura(escuela, ahora=None):
    """Manda un email a cada interesada pendiente con el link para inscribirse
    en la cohorte de la página principal. Solo si la inscripción está abierta.
    Cada interesada recibe el aviso una sola vez."""
    ahora = ahora or timezone.now()
    motivo = motivo_para_no_avisar(escuela, ahora)
    if motivo:
        raise ErrorDeNegocio(motivo, code="inscripcion_cerrada")
    edicion = escuela.edicion_destacada
    with transaction.atomic():
        ids = list(
            Interesada.objects.select_for_update(skip_locked=True, of=("self",))
            .filter(escuela=escuela, avisada_en__isnull=True, residencia__isnull=True)
            .values_list("pk", flat=True)
        )
        Interesada.objects.filter(pk__in=ids).update(avisada_en=ahora, avisada_para=edicion)
        if ids:
            # Una sola tarea con todos los ids: el request no arma ni encola cada email.
            transaction.on_commit(lambda: _encolar_avisos(ids, edicion.pk), robust=True)
    return len(ids)


def _encolar_avisos(ids, edicion_id):
    from .tasks import enviar_avisos_apertura

    try:
        enviar_avisos_apertura.delay(ids, edicion_id)
    except Exception:
        logger.exception("No se pudieron encolar los avisos de apertura (%s interesadas).", len(ids))


def enviar_avisos(ids, edicion_id):
    """Corre en el worker: encola un email por interesada (cada uno con sus reintentos)."""
    from cursos.models import Edicion

    edicion = Edicion.objects.select_related("curso__escuela").get(pk=edicion_id)
    escuela = edicion.curso.escuela
    link = f"{settings.FRONTEND_URL}/inscripcion/{edicion.slug}"
    asunto = f"{escuela.nombre}: abrió la inscripción a {edicion.curso.nombre}"
    for interesada in Interesada.objects.filter(pk__in=ids):
        cuerpo = render_to_string(
            "emails/inscripcion_abierta.txt",
            {"interesada": interesada, "escuela": escuela, "edicion": edicion, "curso": edicion.curso, "link": link},
        )
        enviar_email.delay(asunto, cuerpo, [interesada.email], escuela.email_contacto)


def exportar_csv(queryset):
    """CSV para Excel en español: UTF-8 con BOM y separador ";"."""
    from inscripciones.panel import _celda_segura

    salida = io.StringIO()
    salida.write("﻿")
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(["Nombre", "Email", "Lista", "Pidió", "Se anotó", "Avisada"])
    for i in queryset.select_related("residencia"):
        escritor.writerow(
            [
                _celda_segura(i.nombre),
                _celda_segura(i.email),
                _celda_segura(i.residencia.nombre) if i.residencia else "Formación",
                "Me interesa" if i.residencia else i.get_motivo_display(),
                timezone.localtime(i.created_at).strftime("%d/%m/%Y %H:%M"),
                timezone.localtime(i.avisada_en).strftime("%d/%m/%Y %H:%M") if i.avisada_en else "",
            ]
        )
    return salida.getvalue()
