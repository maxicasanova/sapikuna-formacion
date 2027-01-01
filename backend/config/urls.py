from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from core.limites import login_admin_limitado
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import IsAuthenticated


def health_check(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    # Antes que admin.site.urls: el mismo login, con límite de intentos.
    path("admin/login/", login_admin_limitado),
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_check, name="health"),
    path("api/v1/auth/", include("usuarios.urls")),
    path("api/v1/publico/", include("cursos.urls")),
    path("api/v1/", include("inscripciones.urls")),
    path("api/v1/pagos/", include("pagos.urls")),
    path("api/v1/escuela/", include("cursos.urls_escuela")),
    path("api/v1/", include("campus.urls")),
    path("api/v1/", include("archivos.urls")),
    path("api/v1/", include("interesadas.urls")),
    path("api/v1/", include("talleres.urls")),
    path("api/v1/", include("notificaciones.urls")),
    path("api/v1/", include("actividades.urls")),
    path("api/v1/", include("escuelas.urls")),
]

if settings.EXPONER_DOCS_API:
    # Nunca abiertas sin login. En producción no se registran (404 real).
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(permission_classes=[IsAuthenticated]), name="schema"),
        path(
            "api/docs/",
            SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[IsAuthenticated]),
            name="swagger-ui",
        ),
    ]
