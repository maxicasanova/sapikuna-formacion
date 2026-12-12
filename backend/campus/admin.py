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


@admin.register(Clase)
class ClaseAdmin(admin.ModelAdmin):
    list_display = ("titulo", "edicion", "tipo", "inicio", "cancelada")
    list_filter = ("edicion", "tipo", "cancelada")
