from django.contrib import admin

from .models import Curso, Edicion, PlanPago


@admin.register(Curso)
class CursoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "escuela", "modalidad", "publicado")
    list_filter = ("escuela", "modalidad", "publicado")
    prepopulated_fields = {"slug": ("nombre",)}


class PlanPagoInline(admin.StackedInline):
    model = PlanPago
    extra = 0
    fields = (
        ("nombre", "orden", "activo"),
        "descripcion",
        ("tipo", "moneda"),
        ("monto_matricula", "monto_cuota", "cantidad_cuotas"),
        ("fecha_primera_cuota", "dia_vencimiento"),
    )


@admin.register(Edicion)
class EdicionAdmin(admin.ModelAdmin):
    list_display = ("__str__", "fecha_inicio", "cupo", "inscripcion_abierta")
    list_filter = ("inscripcion_abierta", "curso")
    prepopulated_fields = {"slug": ("nombre",)}
    inlines = [PlanPagoInline]
