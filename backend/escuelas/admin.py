from django.contrib import admin

from .models import Escuela


@admin.register(Escuela)
class EscuelaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "slug", "email_contacto", "activa")
    prepopulated_fields = {"slug": ("nombre",)}
    # Se edita desde el panel ("La escuela"), que valida la forma del contenido.
    exclude = ("pagina_institucional",)
