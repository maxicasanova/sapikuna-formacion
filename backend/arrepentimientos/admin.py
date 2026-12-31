from django.contrib import admin

from .models import SolicitudArrepentimiento


@admin.register(SolicitudArrepentimiento)
class SolicitudArrepentimientoAdmin(admin.ModelAdmin):
    """Lo que pidió la persona queda fijo; la escuela solo marca la atención y anota."""

    list_display = ("codigo", "nombre", "email", "referencia", "atendida", "created_at")
    list_filter = ("atendida", "escuela")
    search_fields = ("codigo", "nombre", "email", "documento")
    readonly_fields = (
        "escuela", "codigo", "nombre", "email", "documento", "telefono", "referencia", "motivo", "usuario", "created_at",
    )
    fields = readonly_fields + ("atendida", "notas_escuela")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        # Solo superusuario: para atender un pedido de supresión (Ley 25.326).
        return request.user.is_superuser
