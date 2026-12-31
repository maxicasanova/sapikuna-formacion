from django.contrib import admin

from .models import Interesada, Residencia


@admin.register(Interesada)
class InteresadaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "escuela", "residencia", "created_at", "avisada_en")
    list_filter = ("escuela", "residencia", "avisada_en")
    list_select_related = ("escuela", "residencia")
    search_fields = ("nombre", "email")
    readonly_fields = ("created_at", "avisada_en", "avisada_para")


@admin.register(Residencia)
class ResidenciaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "fecha", "lugar", "visible", "orden")
    list_filter = ("escuela", "visible")
