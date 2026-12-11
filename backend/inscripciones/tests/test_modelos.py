import pytest
from django.db import IntegrityError, transaction

from escuelas.tests.factories import InscripcionFactory
from inscripciones.models import Inscripcion


@pytest.mark.django_db
def test_should_block_second_active_enrollment_when_same_person_and_edition():
    inscripcion = InscripcionFactory(estado=Inscripcion.Estado.PENDIENTE_PAGO)
    with pytest.raises(IntegrityError), transaction.atomic():
        InscripcionFactory(alumna=inscripcion.alumna, plan=inscripcion.plan, estado=Inscripcion.Estado.LISTA_ESPERA)


@pytest.mark.django_db
def test_should_allow_new_enrollment_when_previous_one_was_cancelled():
    inscripcion = InscripcionFactory(estado=Inscripcion.Estado.CANCELADA)
    nueva = InscripcionFactory(alumna=inscripcion.alumna, plan=inscripcion.plan, estado=Inscripcion.Estado.CONFIRMADA)
    assert nueva.pk != inscripcion.pk


@pytest.mark.django_db
def test_should_show_person_edition_and_state_when_printing_enrollment():
    inscripcion = InscripcionFactory(estado=Inscripcion.Estado.CONFIRMADA)
    assert "Confirmada" in str(inscripcion)
