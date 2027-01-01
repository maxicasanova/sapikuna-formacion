from django.contrib import admin

from .models import Actividad, ArchivoEntrega, Entrega


@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ("titulo", "modulo", "fecha_limite", "publicada")
    list_filter = ("publicada", "modulo__edicion")
    readonly_fields = ("anunciada_en",)


class ArchivoEntregaInline(admin.TabularInline):
    model = ArchivoEntrega
    extra = 0
    can_delete = False
    readonly_fields = ("archivo", "orden")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Entrega)
class EntregaAdmin(admin.ModelAdmin):
    """No se edita: se corrige desde el panel, que avisa a la alumna. Se puede
    borrar si una alumna pide eliminar sus datos (sus archivos los borra la
    limpieza diaria)."""

    list_display = ("actividad", "alumna", "estado", "entregada_en")
    list_filter = ("estado",)
    inlines = [ArchivoEntregaInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
