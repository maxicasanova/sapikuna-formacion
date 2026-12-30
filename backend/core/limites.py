"""Límite de intentos del ingreso al Django Admin (el login del sitio ya tiene el suyo)."""
from django.contrib import admin
from django.http import HttpResponse
from rest_framework.throttling import SimpleRateThrottle


class LimiteAdmin(SimpleRateThrottle):
    # La tasa vive acá: prod.py reemplaza entero DEFAULT_THROTTLE_RATES.
    scope = "admin-login"
    rate = "20/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


def login_admin_limitado(request, extra_context=None):
    """Cada envío del formulario cuenta como intento, por IP."""
    if request.method == "POST" and not LimiteAdmin().allow_request(request, None):
        return HttpResponse(
            "Demasiados intentos. Probá de nuevo en una hora.", status=429, content_type="text/plain; charset=utf-8"
        )
    return admin.site.login(request, extra_context)
