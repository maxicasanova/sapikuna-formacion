from django.contrib import admin

from .models import Archivo


@admin.register(Archivo)
class ArchivoAdmin(admin.ModelAdmin):
    """Solo lectura: se suben y se borran desde el panel (y la limpieza diaria)."""

    list_display = ("nombre", "tipo", "tamanio_bytes", "subido_por", "created_at")
    list_filter = ("tipo",)
    readonly_fields = [f.name for f in Archivo._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
