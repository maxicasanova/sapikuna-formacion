from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    ActividadesDeCohorteView,
    ActividadEscuelaViewSet,
    ArchivoEntregaAlumnaView,
    ArchivoEntregaEscuelaView,
    CorregirEntregaView,
    EntregarView,
    SubirArchivoEntregaView,
)

router = SimpleRouter()
router.register("escuela/actividades", ActividadEscuelaViewSet, basename="panel-actividad")

urlpatterns = [
    path("actividades/ediciones/<int:edicion_id>/", ActividadesDeCohorteView.as_view(), name="actividades"),
    path("actividades/archivos/", SubirArchivoEntregaView.as_view(), name="entrega-subir"),
    path("actividades/archivos/<uuid:archivo_id>/", ArchivoEntregaAlumnaView.as_view(), name="entrega-archivo"),
    path("actividades/<int:actividad_id>/entregar/", EntregarView.as_view(), name="entregar"),
    path("escuela/entregas/<int:entrega_id>/corregir/", CorregirEntregaView.as_view(), name="entrega-corregir"),
    path("escuela/entregas/archivos/<uuid:archivo_id>/", ArchivoEntregaEscuelaView.as_view(), name="entrega-archivo-escuela"),
    *router.urls,
]
