from django.contrib import admin

from .models import Acceso, Leccion, MaterialTaller, Pack, Solicitud, Taller


class LeccionInline(admin.TabularInline):
    model = Leccion
    extra = 0


class MaterialInline(admin.TabularInline):
    model = MaterialTaller
    extra = 0
    raw_id_fields = ("archivo",)


@admin.register(Taller)
class TallerAdmin(admin.ModelAdmin):
    list_display = ("nombre", "nivel", "precio", "publicado", "orden")
    list_filter = ("publicado", "nivel")
    prepopulated_fields = {"slug": ("nombre",)}
    inlines = [LeccionInline, MaterialInline]


@admin.register(Pack)
class PackAdmin(admin.ModelAdmin):
    list_display = ("nombre", "precio", "publicado")
    prepopulated_fields = {"slug": ("nombre",)}
    filter_horizontal = ("talleres",)


@admin.register(Acceso)
class AccesoAdmin(admin.ModelAdmin):
    list_display = ("alumna", "taller", "origen", "otorgado_en", "revocado_en")
    list_filter = ("taller", "origen")
    search_fields = ("alumna__email",)
    raw_id_fields = ("alumna", "otorgado_por", "revocado_por")


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "pais", "taller", "pack", "created_at", "atendida_en")
    search_fields = ("email", "nombre")
