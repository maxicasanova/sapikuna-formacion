"""Configuración de la oferta desde el panel de la escuela: cursos, cohortes
y planes de pago. Las reglas que protegen a quien ya se inscribió viven acá.

- Lo que pagó o debe una inscripta ya quedó guardado en sus pagos: cambiar
  un precio nunca la afecta. Igual, un plan con inscripciones no cambia su
  estructura económica (tipo, moneda, montos, cuotas, vencimientos): se
  desactiva y se crea uno nuevo, así el panel y los reportes no mezclan precios.
- El cupo no puede bajar de los lugares ya ocupados (con lock de la edición,
  como toda operación de cupo).
- El slug de una cohorte con inscripciones no cambia (rompería los links ya
  compartidos).
- La dirección (slug) de una formación o cohorte nueva la arma el backend, y
  las dos nacen sin mostrarse: la formación sin publicar y la cohorte con la
  inscripción cerrada, salvo que se pida abrirla.
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.text import slugify
from rest_framework.exceptions import ValidationError

from core.exceptions import ErrorDeNegocio
from escuelas.models import Escuela

from .models import Curso, Edicion, PlanPago
from .services import lugares_ocupados

CAMPOS_ECONOMICOS_PLAN = {
    "tipo", "moneda", "monto_matricula", "monto_cuota", "cantidad_cuotas", "fecha_primera_cuota", "dia_vencimiento",
}


def _validar_y_guardar(instancia, datos):
    for campo, valor in datos.items():
        setattr(instancia, campo, valor)
    try:
        instancia.full_clean()
    except DjangoValidationError as error:
        raise ValidationError(error.message_dict)
    instancia.save()
    return instancia


def _slug_libre(texto, queryset, alternativa):
    """Slug a partir del texto; si ya existe en el queryset, suma -2, -3…"""
    base = slugify(texto)[:190].strip("-") or alternativa
    slug, numero = base, 2
    while queryset.filter(slug=slug).exists():
        slug, numero = f"{base}-{numero}", numero + 1
    return slug


def crear_curso(datos):
    with transaction.atomic():
        # TODO multi-escuela: la escuela del usuario. Hoy hay una sola activa.
        # El lock evita que dos altas a la vez elijan el mismo slug.
        escuela = Escuela.objects.select_for_update(of=("self",)).filter(activa=True).first()
        if escuela is None:
            raise ErrorDeNegocio("No hay una escuela activa.", code="sin_escuela")
        slug = _slug_libre(datos["nombre"], Curso.objects.filter(escuela=escuela), "formacion")
        return _validar_y_guardar(Curso(escuela=escuela, slug=slug), {**datos, "publicado": False})


def actualizar_curso(curso, datos):
    return _validar_y_guardar(curso, datos)


def crear_edicion(datos):
    with transaction.atomic():
        curso = datos["curso"]
        Escuela.objects.select_for_update(of=("self",)).get(pk=curso.escuela_id)
        if not datos.get("slug"):
            texto = f"{curso.slug[:180]}-{datos['fecha_inicio'].year}"
            datos = {**datos, "slug": _slug_libre(texto, Edicion.objects.all(), "cohorte")}
        return _validar_y_guardar(Edicion(), datos)


def actualizar_edicion(edicion, datos):
    with transaction.atomic():
        edicion = Edicion.objects.select_for_update(of=("self",)).get(pk=edicion.pk)
        if "slug" in datos and datos["slug"] != edicion.slug and edicion.inscripciones.exists():
            raise ErrorDeNegocio(
                "Esta cohorte ya tiene inscripciones: cambiar la dirección rompería los links compartidos.",
                code="slug_con_inscripciones",
            )
        if "cupo" in datos and datos["cupo"] is not None:
            ocupados = lugares_ocupados(edicion)
            if datos["cupo"] < ocupados:
                raise ErrorDeNegocio(
                    f"Ya hay {ocupados} lugares ocupados: el cupo no puede ser menor.",
                    code="cupo_menor_que_ocupados",
                )
        return _validar_y_guardar(edicion, datos)


def crear_plan(datos):
    with transaction.atomic():
        Edicion.objects.select_for_update(of=("self",)).get(pk=datos["edicion"].pk)
        return _validar_y_guardar(PlanPago(), datos)


def plan_tiene_inscripciones(plan):
    return plan.inscripciones.exists()


def actualizar_plan(plan, datos):
    # Lock de la edición primero (como toda operación sobre la oferta y el cupo):
    # crear_inscripcion la bloquea antes de leer el plan, así que nadie puede
    # inscribirse con el precio viejo mientras este cambio está en curso.
    with transaction.atomic():
        Edicion.objects.select_for_update(of=("self",)).get(pk=plan.edicion_id)
        plan = PlanPago.objects.select_for_update().get(pk=plan.pk)
        cambios_economicos = {
            campo for campo in CAMPOS_ECONOMICOS_PLAN & datos.keys() if getattr(plan, campo) != datos[campo]
        }
        if cambios_economicos and plan_tiene_inscripciones(plan):
            raise ErrorDeNegocio(
                "Este plan ya tiene inscripciones, así que su precio y sus cuotas no se cambian. "
                "Desactivalo y creá un plan nuevo con los valores nuevos.",
                code="plan_con_inscripciones",
            )
        if "edicion" in datos and datos["edicion"] != plan.edicion:
            raise ErrorDeNegocio("Un plan no se puede mover a otra cohorte.", code="plan_otra_edicion")
        return _validar_y_guardar(plan, datos)
