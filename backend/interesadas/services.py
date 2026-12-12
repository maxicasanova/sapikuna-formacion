"""Lista de interesadas: anotarse desde la página y avisarles cuando abre la inscripción."""

import csv
import io
import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from django.template.loader import render_to_string
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email
from cursos.serializers import inscripcion_abierta_ahora

from .models import Interesada

logger = logging.getLogger(__name__)


def anotar(escuela, nombre, email):
    """Anota o actualiza el nombre de quien ya estaba esperando. Nunca dice si
    el email ya estaba (la respuesta pública es siempre la misma)."""
    email = email.strip().lower()
    edicion = escuela.edicion_destacada
    pendiente = Interesada.objects.filter(escuela=escuela, email=email, avisada_en__isnull=True).first()
    if pendiente:
        pendiente.nombre = nombre
        pendiente.edicion = edicion
        pendiente.save(update_fields=["nombre", "edicion"])
        return pendiente
    try:
        with transaction.atomic():
            return Interesada.objects.create(escuela=escuela, edicion=edicion, nombre=nombre, email=email)
    except IntegrityError:  # dos envíos a la vez del mismo email
        return Interesada.objects.get(escuela=escuela, email=email, avisada_en__isnull=True)


def avisar_apertura(escuela, ahora=None):
    """Manda un email a cada interesada pendiente con el link para inscribirse
    en la cohorte de la página principal. Solo si la inscripción está abierta.
    Cada interesada recibe el aviso una sola vez."""
    ahora = ahora or timezone.now()
    edicion = escuela.edicion_destacada
    if edicion is None or not edicion.curso.publicado or not inscripcion_abierta_ahora(edicion, ahora):
        raise ErrorDeNegocio(
            "Para avisar, la cohorte de la página principal tiene que tener la inscripción abierta.",
            code="inscripcion_cerrada",
        )
    link = f"{settings.FRONTEND_URL}/inscripcion/{edicion.slug}"
    asunto = f"{escuela.nombre}: abrió la inscripción a {edicion.curso.nombre}"
    with transaction.atomic():
        pendientes = list(
            Interesada.objects.select_for_update(skip_locked=True).filter(escuela=escuela, avisada_en__isnull=True)
        )
        for interesada in pendientes:
            cuerpo = render_to_string(
                "emails/inscripcion_abierta.txt",
                {"interesada": interesada, "escuela": escuela, "edicion": edicion, "curso": edicion.curso, "link": link},
            )
            transaction.on_commit(_encolador(asunto, cuerpo, interesada.email, escuela.email_contacto), robust=True)
        Interesada.objects.filter(pk__in=[i.pk for i in pendientes]).update(avisada_en=ahora, avisada_para=edicion)
    return len(pendientes)


def _encolador(asunto, cuerpo, email, responder_a):
    def encolar():
        try:
            enviar_email.delay(asunto, cuerpo, [email], responder_a)
        except Exception:
            logger.exception("No se pudo encolar el aviso de apertura para %s", email)

    return encolar


def exportar_csv(queryset):
    """CSV para Excel en español: UTF-8 con BOM y separador ";"."""
    from inscripciones.panel import _celda_segura

    salida = io.StringIO()
    salida.write("﻿")
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(["Nombre", "Email", "Se anotó", "Avisada"])
    for i in queryset:
        escritor.writerow(
            [
                _celda_segura(i.nombre),
                _celda_segura(i.email),
                timezone.localtime(i.created_at).strftime("%d/%m/%Y %H:%M"),
                timezone.localtime(i.avisada_en).strftime("%d/%m/%Y %H:%M") if i.avisada_en else "",
            ]
        )
    return salida.getvalue()
