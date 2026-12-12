from datetime import date, timedelta
from decimal import Decimal

import factory
from django.utils import timezone

from cursos.models import Curso, Edicion, PlanPago
from escuelas.models import Escuela
from inscripciones.models import Inscripcion
from usuarios.tests.factories import UsuarioFactory


class EscuelaFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Escuela

    nombre = factory.Sequence(lambda n: f"Escuela {n}")
    slug = factory.Sequence(lambda n: f"escuela-{n}")
    email_contacto = "contacto@escuela.com"


class CursoFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Curso

    escuela = factory.SubFactory(EscuelaFactory)
    nombre = factory.Sequence(lambda n: f"Curso {n}")
    slug = factory.Sequence(lambda n: f"curso-{n}")
    publicado = True


class EdicionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Edicion

    curso = factory.SubFactory(CursoFactory)
    nombre = "Cohorte de prueba"
    slug = factory.Sequence(lambda n: f"edicion-{n}")
    fecha_inicio = factory.LazyFunction(lambda: date.today() + timedelta(days=60))
    fecha_fin = factory.LazyFunction(lambda: date.today() + timedelta(days=240))
    cupo = 10
    inscripcion_abierta = True


class PlanPagoFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PlanPago

    edicion = factory.SubFactory(EdicionFactory)
    nombre = "Pago único"
    tipo = PlanPago.Tipo.UNICO
    monto_cuota = Decimal("100000.00")
    cantidad_cuotas = 1


class InscripcionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Inscripcion

    alumna = factory.SubFactory(UsuarioFactory)
    plan = factory.SubFactory(PlanPagoFactory)
    edicion = factory.SelfAttribute("plan.edicion")
    estado = Inscripcion.Estado.CONFIRMADA
    documento = "30111222"
    telefono = "+54 9 381 555 0000"
    pais = "Argentina"
    provincia_ciudad = "Tucumán"
    acepto_terminos_en = factory.LazyFunction(timezone.now)
