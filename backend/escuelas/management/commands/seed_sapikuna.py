"""Carga inicial idempotente: escuela Sapikuna, la diplomatura y su cohorte 2027.

Los montos son de ejemplo (1.00) a propósito, para que nadie los confunda con
precios reales: los valores definitivos se cargan por Django Admin.
"""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction

from cursos.models import Curso, Edicion, PlanPago
from escuelas.models import Escuela

GRUPO_ADMINISTRACION = "Administración de la escuela"
PERMISOS_ADMINISTRACION = [
    ("inscripciones", "puede_ver_inscripciones"),
    ("inscripciones", "puede_exportar_inscripciones"),
    ("inscripciones", "puede_gestionar_inscripciones"),
    ("cursos", "puede_gestionar_oferta"),
    ("campus", "puede_gestionar_campus"),
]
MONTO_EJEMPLO = Decimal("1.00")


class Command(BaseCommand):
    help = "Crea (si no existen) la escuela Sapikuna, la diplomatura, la cohorte 2027 y planes de ejemplo."

    @transaction.atomic
    def handle(self, *args, **options):
        escuela, _ = Escuela.objects.get_or_create(
            slug="sapikuna",
            defaults={"nombre": "Sapikuna — Taller & Estudio Textil", "email_contacto": "sapikuna.virtual@gmail.com"},
        )
        curso, _ = Curso.objects.get_or_create(
            escuela=escuela,
            slug="diplomatura-formacion-integral-telar",
            defaults={
                "nombre": "Diplomatura en Formación Integral en Telar",
                "bajada": "Un año para aprender el oficio del telar desde la técnica, la historia y el vínculo.",
                "modalidad": Curso.Modalidad.HIBRIDA,
                "publicado": True,
            },
        )
        edicion, edicion_creada = Edicion.objects.get_or_create(
            slug="diplomatura-2027",
            defaults={
                "curso": curso,
                "nombre": "Cohorte abril 2027",
                "fecha_inicio": date(2027, 4, 5),
                "fecha_fin": date(2027, 9, 17),
                "cupo": None,  # sin límite por ahora (decisión de la escuela)
                "inscripcion_abierta": False,
                "lugar_presencial": "San Miguel de Tucumán",
            },
        )
        if not edicion.planes.exists():
            PlanPago.objects.create(
                edicion=edicion, nombre="Pago único", descripcion="Sin matrícula", tipo=PlanPago.Tipo.UNICO,
                monto_cuota=MONTO_EJEMPLO, cantidad_cuotas=1, orden=1,
            )
            PlanPago.objects.create(
                edicion=edicion, nombre="Matrícula + cuotas",
                descripcion="Matrícula y cuotas mensuales de abril a septiembre",
                tipo=PlanPago.Tipo.MATRICULA_CUOTAS, monto_matricula=MONTO_EJEMPLO, monto_cuota=MONTO_EJEMPLO,
                cantidad_cuotas=6, fecha_primera_cuota=date(2027, 4, 10), dia_vencimiento=10, orden=2,
            )
            PlanPago.objects.create(
                edicion=edicion, nombre="Desde el exterior", descripcion="Pago único en dólares",
                moneda=PlanPago.Moneda.USD, tipo=PlanPago.Tipo.UNICO, monto_cuota=MONTO_EJEMPLO,
                cantidad_cuotas=1, orden=3,
            )

        grupo, _ = Group.objects.get_or_create(name=GRUPO_ADMINISTRACION)
        permisos = Permission.objects.filter(
            content_type__app_label__in={app for app, _ in PERMISOS_ADMINISTRACION},
            codename__in=[codename for _, codename in PERMISOS_ADMINISTRACION],
        )
        grupo.permissions.add(*permisos)

        estado = "creada" if edicion_creada else "ya existía"
        self.stdout.write(self.style.SUCCESS(f"Sapikuna lista. Edición '{edicion.slug}' {estado}."))
        self.stdout.write(
            self.style.WARNING("Los montos de los planes son de ejemplo (1.00): cargá los reales en Django Admin.")
        )
