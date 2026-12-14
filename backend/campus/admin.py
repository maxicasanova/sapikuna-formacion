from django.contrib import admin

from .models import Clase, Material, Modulo


class MaterialInline(admin.TabularInline):
    model = Material
    extra = 0


@admin.register(Modulo)
class ModuloAdmin(admin.ModelAdmin):
    list_display = ("titulo", "edicion", "orden", "disponible_desde")
    list_filter = ("edicion",)
    inlines = [MaterialInline]
    # El detalle semanal se edita desde el panel, que lo valida
    # (ModuloEscuelaSerializer); como JSON crudo podría romper Mi formación.
    readonly_fields = ("semanas",)


@admin.register(Clase)
class ClaseAdmin(admin.ModelAdmin):
    list_display = ("titulo", "edicion", "tipo", "inicio", "cancelada")
    list_filter = ("edicion", "tipo", "cancelada")
