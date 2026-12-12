from django.contrib import admin

from .models import Interesada


@admin.register(Interesada)
class InteresadaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "email", "escuela", "created_at", "avisada_en")
    list_filter = ("escuela", "avisada_en")
    search_fields = ("nombre", "email")
    readonly_fields = ("created_at", "avisada_en", "avisada_para")
