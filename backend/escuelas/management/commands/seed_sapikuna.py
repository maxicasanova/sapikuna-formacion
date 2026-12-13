"""Carga inicial idempotente: escuela Sapikuna, la diplomatura y su cohorte 2027.

Los montos son de ejemplo (1.00) a propósito, para que nadie los confunda con
precios reales: los valores definitivos se cargan por Django Admin.
"""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction

from cursos.models import Curso, Edicion, PaginaCurso, PlanPago
from cursos.pagina import ContenidoPaginaSerializer
from escuelas.models import Escuela

GRUPO_ADMINISTRACION = "Administración de la escuela"
PERMISOS_ADMINISTRACION = [
    ("inscripciones", "puede_ver_inscripciones"),
    ("inscripciones", "puede_exportar_inscripciones"),
    ("inscripciones", "puede_gestionar_inscripciones"),
    ("cursos", "puede_gestionar_oferta"),
    ("cursos", "puede_editar_pagina"),
    ("campus", "puede_gestionar_campus"),
    ("talleres", "puede_gestionar_talleres"),
]
MONTO_EJEMPLO = Decimal("1.00")

# Textos iniciales de la página de la diplomatura (salen del material
# institucional de Sapikuna). Después se editan desde el panel.
PAGINA_DIPLOMATURA = {
    "etiqueta": "DIPLOMATURA",
    "chips": ["Híbrida: presencial + virtual", "Sin conocimientos previos"],
    "credenciales": [
        {"titulo": "Interés Cultural", "texto": "Declarado por el Ente Cultural de Tucumán (Res. N.º 1739/01 ECT)"},
        {"titulo": "Sello Marca Tucumán", "texto": "Distinción del IDEP sostenida desde 2018"},
        {"titulo": "Desde 2010", "texto": "Taller de telar con alumnas de todo el país y del exterior"},
        {"titulo": "Aval internacional", "texto": "Carta de aval de L'Isola Felice (Italia), IAAL y UMPPL"},
    ],
    "modalidad": {
        "titulo": "Cómo se cursa",
        "intro": "La práctica del telar necesita tiempo y acompañamiento: por eso la cursada combina tres formas de encuentro.",
        "items": [
            {"titulo": "Encuentros presenciales", "texto": "Seminarios intensivos de taller en San Miguel de Tucumán, para trabajar en el telar con acompañamiento directo."},
            {"titulo": "Clases sincrónicas virtuales", "texto": "Clases teóricas en vivo por videollamada. Quedan grabadas para verlas cuando quieras."},
            {"titulo": "Seguimiento asincrónico", "texto": "Tutorías, material y entregas de tus muestrarios desde la plataforma, con devolución de las docentes."},
        ],
    },
    "programa": {
        "titulo": "Qué vas a aprender",
        "intro": "Generalidades del telar: la palabra, la materia y el vínculo. Tres cátedras que dialogan entre sí, dictadas por especialistas en cada campo.",
        "bloques": [
            {"etiqueta": "CÁTEDRA A", "titulo": "Taller proyectual y técnicas", "temas": [
                "Física de la tensión, densidad e interrelación de fibras",
                "Tejido balanceado, faz de trama y faz de urdimbre",
                "Urdido, montaje y control de bordes en bastidores",
            ]},
            {"etiqueta": "CÁTEDRA B", "titulo": "Historia, antropología e identidad", "temas": [
                "Vocabulario textil del NOA y del Abya Yala",
                "El textil como hecho cultural; historia del telar en Latinoamérica",
                "Trama vincular: el vínculo persona-telar y el valor del proceso",
            ]},
            {"etiqueta": "CÁTEDRA C", "titulo": "Morfología, tecnología y gestión", "temas": [
                "Fibras naturales: lana de oveja, algodón y llama",
                "Alfabetización visual: punto, línea, plano y textura",
                "Diseño técnico y ficha técnica de urdido",
            ]},
        ],
    },
    "direccion": {
        "etiqueta": "DIRECCIÓN ACADÉMICA",
        "nombre": "Prof. Marisa Taborelli",
        "parrafos": [
            "Docente, psicóloga social y artista textil. Fundó el taller Sapikuna en 2010 para enseñar, difundir y rescatar el arte textil de la región, y resignificarlo desde un lenguaje contemporáneo.",
            'Autora del "Manual de Tapiz en Telar" (2013) y de "La Práctica Textil" (2022). Co-organizadora del Encuentro de Arte Textil de Buenos Aires.',
        ],
    },
    "valores": {
        "titulo": "Valores e inscripción",
        "intro": "Elegí cómo pagar. Podés abonar con Mercado Pago, con tarjeta, débito o dinero en cuenta.",
        "requisitos": "Para cursar necesitás conexión a internet, una computadora con cámara y micrófono, manejo básico de videollamadas y YouTube, y poder asistir a los encuentros presenciales en San Miguel de Tucumán.",
    },
    "cierre": {
        "titulo": "Reservá tu lugar en la cohorte 2027",
        "texto": "Las clases empiezan en abril. La inscripción se confirma con el primer pago.",
    },
}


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

        if not PaginaCurso.objects.filter(curso=curso).exists():
            entrada = ContenidoPaginaSerializer(data=PAGINA_DIPLOMATURA)
            entrada.is_valid(raise_exception=True)
            PaginaCurso.objects.create(curso=curso, contenido=entrada.validated_data)
        if escuela.edicion_destacada_id is None:
            escuela.edicion_destacada = edicion
            escuela.save(update_fields=["edicion_destacada"])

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
