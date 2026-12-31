"""Residencias y especializaciones: propuestas a las que la gente se anota como
interesada, aunque la fecha esté por confirmar. No reservan lugar ni cobran.
Spec: docs/specs/residencias-videos-instagram.md."""

import logging

from django.db import transaction
from django.db.models import RestrictedError
from django.template.loader import render_to_string
from django.utils import timezone

from core.exceptions import ErrorDeNegocio
from core.tasks import enviar_email

from .models import Interesada, Residencia

logger = logging.getLogger(__name__)


def visibles(escuela):
    return Residencia.objects.filter(escuela=escuela, visible=True)


def borrar(residencia):
    """Solo si no se anotó nadie: si no, se perdería la lista."""
    try:
        residencia.delete()
    except RestrictedError:
        raise ErrorDeNegocio(
            "Ya hay personas anotadas en esta residencia. Ocultala en vez de borrarla.", code="residencia_con_interesadas"
        )


def motivo_para_no_avisar(residencia):
    """None si hoy se puede avisar; si no, el motivo para mostrar en el panel."""
    if not residencia.visible:
        return "Para avisar, la residencia tiene que estar visible en la página."
    if not residencia.fecha.strip():
        return "Para avisar, primero escribí la fecha de la residencia."
    return None


def avisar(residencia, ahora=None):
    """Un email a cada pendiente de esta residencia, una sola vez, con los datos cargados."""
    ahora = ahora or timezone.now()
    motivo = motivo_para_no_avisar(residencia)
    if motivo:
        raise ErrorDeNegocio(motivo, code="residencia_sin_datos")
    with transaction.atomic():
        ids = list(
            Interesada.objects.select_for_update(skip_locked=True, of=("self",))
            .filter(residencia=residencia, avisada_en__isnull=True)
            .values_list("pk", flat=True)
        )
        Interesada.objects.filter(pk__in=ids).update(avisada_en=ahora)
        if ids:
            transaction.on_commit(lambda: _encolar(ids, residencia.pk), robust=True)
    return len(ids)


def _encolar(ids, residencia_id):
    from .tasks import enviar_avisos_residencia

    try:
        enviar_avisos_residencia.delay(ids, residencia_id)
    except Exception:
        logger.exception("No se pudieron encolar los avisos de la residencia %s (%s interesadas).", residencia_id, len(ids))


def enviar_avisos(ids, residencia_id):
    """Corre en el worker: encola un email por interesada (cada uno con sus reintentos)."""
    residencia = Residencia.objects.select_related("escuela").get(pk=residencia_id)
    escuela = residencia.escuela
    for interesada in Interesada.objects.filter(pk__in=ids):
        cuerpo = render_to_string(
            "emails/novedades_residencia.txt",
            {"interesada": interesada, "escuela": escuela, "residencia": residencia},
        )
        enviar_email.delay(f"{escuela.nombre}: novedades de {residencia.nombre}", cuerpo, [interesada.email], escuela.email_contacto)
