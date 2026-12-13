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
from escuelas.pagina import ContenidoEscuelaSerializer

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
            "Se formó junto a la artista Martha Forté (Tucumán) y el maestro Máximo Laura (Lima, Perú). Expone en salones y muestras de Argentina, Italia, España, Uruguay y México, y da talleres en encuentros como Hilaku (Zaragoza), el Festival de la Lana (Chile) y la Universidad Nacional Mayor de San Marcos (Perú).",
        ],
        "cita": "Trabajar sobre el texto y el textil es un eje constante en mi obra. Como artista y psicóloga social, el mensaje —ese texto que se transforma en trama— es el corazón de mis creaciones.",
        "distinciones": [
            "Doctora Honoris Causa en Ciencias Sociales y Humanidades (2025) — IAAL, UMPPL y L'Isola Felice, Italia",
            "Premio Internacional Mujeres por la Paz (2024) — Foro Mundial Mujeres de Iberoamérica",
            "Mujer Tucu-Humana (2023) — Ente Cultural de Tucumán",
            "Premio Internacional a la Excelencia Cultural (2022) — UMPPL y L'Isola Felice, Italia",
            "Embajadora Cultural Honoraria de Argentina (desde 2020) — UMPPL",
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

# Página "La escuela" (sale del proyecto institucional de Sapikuna). Después se edita desde el panel.
PAGINA_ESCUELA = {
    "titulo": "Sapikuna: raíces que se tejen",
    "bajada": "“Sapikuna” significa “raíces” en quechua. Desde 2010 enseñamos, investigamos y creamos en torno al arte textil en San Miguel de Tucumán.",
    "historia": {
        "titulo": "Nuestra historia",
        "parrafos": [
            "El taller nace de la necesidad de compartir y transmitir el oficio del telar, que guarda memorias y saberes comunitarios que forman parte de la identidad de la región y de la historia misma de la humanidad.",
            "Lo que en 2010 empezó como un pequeño grupo de mujeres apasionadas por el textil recorrió un largo camino: hoy tiene alumnas de distintas provincias y del exterior, y sus obras viajaron a muestras en Italia, España, Uruguay y México.",
            "En 2025 el Ente Cultural de Tucumán declaró al taller de Interés Cultural (Res. N.º 1739/01 ECT), por su labor continua de enseñanza, investigación y creación en torno al arte textil como lenguaje cultural, medio expresivo y herramienta de transformación social.",
        ],
    },
    "objetivos": {
        "titulo": "Qué nos mueve",
        "items": [
            "Fomentar la creación artística individual y colectiva a través del lenguaje textil, especialmente del tejido en telar.",
            "Defender, poner en valor y transmitir saberes comunitarios que son identitarios de la región y forman parte de su patrimonio material e inmaterial.",
            "Resignificar el espacio grupal como ámbito de contención psicosocial, fortaleciendo vínculos sólidos y significativos.",
            "Visibilizar y resignificar prácticas asociadas a lo textil desde una perspectiva crítica, como medio de expresión genuina.",
        ],
    },
    "lineas": {
        "titulo": "Tres líneas de acción",
        "intro": "Sapikuna articula la educación artística, la investigación patrimonial y el trabajo comunitario.",
        "items": [
            {"titulo": "Formación", "texto": "Taller presencial y clínica de obra de marzo a noviembre en San Miguel de Tucumán, talleres virtuales grabados, la Experiencia inmersiva de especialización en tapiz en Tafí del Valle y seminarios intensivos en encuentros textiles."},
            {"titulo": "Investigación y patrimonio", "texto": "Sistematización de técnicas y bibliografía propia —el “Manual de Tapiz en Telar” y “La Práctica Textil”—, investigación patrimonial e intercambio internacional."},
            {"titulo": "Acción social y comunitaria", "texto": "Obras colectivas, abordajes desde la Psicología Social y la trama vincular, y trabajo territorial con instituciones de adultos mayores y de personas con discapacidad."},
        ],
    },
    "trayectoria": {
        "titulo": "Recorrido",
        "hitos": [
            {"anio": "2015", "titulo": "Cátedra de Diseño de la UNT", "texto": "Actividad conjunta con la Universidad Nacional de Tucumán."},
            {"anio": "2016", "titulo": "Haciendo camino al tramar", "texto": "Salón textil por el Bicentenario de la Independencia, itinerante en Córdoba y Buenos Aires."},
            {"anio": "2018", "titulo": "Aunándonos", "texto": "Mural colectivo para el Centro Cultural E. F. Virla, presentado luego en Tafí del Valle y en el Encuentro de Arte Textil de San Isidro."},
            {"anio": "2019", "titulo": "Cuore di donna", "texto": "Muestra colectiva en Salerno, Italia."},
            {"anio": "2019", "titulo": "Savia de mujer", "texto": "Instalación en el MUNT por el mes de la mujer."},
            {"anio": "2020", "titulo": "Libro textil", "texto": "Hecho durante la pandemia y presentado en Hilaku, Zaragoza, España."},
            {"anio": "2021", "titulo": "Frida: libro textil", "texto": "Presentado en forma virtual en la UMPPL, Italia."},
            {"anio": "2023", "titulo": "Tejer a ciegas", "texto": "Actividad del encuentro de escritores por la integración “El Peregrino de las Palabras”, en el MUNT."},
            {"anio": "2024", "titulo": "Tejiendo lazos y atrapando sueños", "texto": "Jornada en la Fundación Espíritu Santo, dedicada a jóvenes y adultos con discapacidad mental."},
            {"anio": "2024", "titulo": "Muñec@s", "texto": "Las “Curanderas”, muñecas que recrean las quitapenas, en el Encuentro de Arte Textil de Buenos Aires."},
            {"anio": "2025", "titulo": "Declaración de Interés Cultural", "texto": "Del Ente Cultural de Tucumán, por la trayectoria del taller desde 2010."},
            {"anio": "2025", "titulo": "Tramando caminos", "texto": "Muestra colectiva en la Casa Histórica – Museo Nacional de la Independencia, con jornadas textiles abiertas al público."},
            {"anio": "2026", "titulo": "Experiencia inmersiva en Tafí del Valle", "texto": "Especialización en tapiz de faz de trama, declarada de Interés Cultural (Res. N.º 0961/01 ECT)."},
        ],
    },
    "galeria": {"titulo": "Galería", "fotos": []},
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
        if not escuela.pagina_institucional:
            entrada = ContenidoEscuelaSerializer(data=PAGINA_ESCUELA)
            entrada.is_valid(raise_exception=True)
            escuela.pagina_institucional = entrada.validated_data
            escuela.save(update_fields=["pagina_institucional"])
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
