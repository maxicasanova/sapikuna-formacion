import threading

import pytest
from django.db import connection

from escuelas.tests.factories import PlanPagoFactory
from inscripciones.models import Inscripcion
from inscripciones.services import crear_inscripcion
from usuarios.tests.factories import UsuarioFactory

DATOS = {"documento": "1", "telefono": "1", "pais": "Argentina"}


@pytest.mark.django_db(transaction=True)
def test_should_sell_the_last_place_only_once_when_two_people_enroll_at_the_same_time():
    plan = PlanPagoFactory(edicion__cupo=1)
    personas = [UsuarioFactory(), UsuarioFactory()]
    barrera = threading.Barrier(len(personas))
    errores = []

    def inscribir(persona):
        try:
            barrera.wait()
            crear_inscripcion(alumna=persona, edicion_id=plan.edicion_id, plan_id=plan.pk, datos=DATOS)
        except Exception as error:  # pragma: no cover - se reporta abajo
            errores.append(error)
        finally:
            connection.close()

    hilos = [threading.Thread(target=inscribir, args=(p,)) for p in personas]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert errores == []
    estados = sorted(Inscripcion.objects.values_list("estado", flat=True))
    assert estados == ["lista_espera", "pendiente_pago"]
