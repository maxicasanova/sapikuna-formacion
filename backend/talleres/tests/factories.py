from decimal import Decimal

import factory

from escuelas.tests.factories import EscuelaFactory
from talleres.models import Leccion, Pack, Taller


class TallerFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Taller

    escuela = factory.SubFactory(EscuelaFactory)
    nombre = factory.Sequence(lambda n: f"Taller {n}")
    slug = factory.Sequence(lambda n: f"taller-{n}")
    nivel = 2
    precio = Decimal("20000.00")
    publicado = True


class LeccionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Leccion

    taller = factory.SubFactory(TallerFactory)
    titulo = factory.Sequence(lambda n: f"Clase {n}")
    video = "dQw4w9WgXcQ"
    duracion_minutos = 10


class PackFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Pack

    escuela = factory.SubFactory(EscuelaFactory)
    nombre = factory.Sequence(lambda n: f"Pack {n}")
    slug = factory.Sequence(lambda n: f"pack-{n}")
    precio = Decimal("30000.00")
    publicado = True
