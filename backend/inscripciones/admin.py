from django.contrib import admin

from pagos.models import Pago

from .models import Inscripcion


class PagoInline(admin.TabularInline):
    model = Pago
    extra = 0
    can_delete = False
    fields = ("concepto", "numero_cuota", "monto", "moneda", "vencimiento", "estado", "aprobado_en")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    """Solo lectura del estado: los cambios de estado pasan por services.py
    (cupo, pagos, emails). Los datos personales sí se pueden corregir."""

    list_display = ("alumna", "edicion", "plan", "estado", "created_at")
    list_filter = ("estado", "edicion")
    search_fields = ("alumna__email", "alumna__first_name", "alumna__last_name", "documento")
    readonly_fields = ("alumna", "edicion", "plan", "estado", "reserva_vence_en", "confirmada_en", "acepto_terminos_en")
    inlines = [PagoInline]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
