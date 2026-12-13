from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    AccesoEscuelaViewSet,
    CatalogoView,
    LeccionEscuelaViewSet,
    MaterialAlumnaView,
    MaterialEscuelaViewSet,
    MisTalleresView,
    MiTallerView,
    PackEscuelaViewSet,
    PackPublicoView,
    SolicitarView,
    SolicitudEscuelaViewSet,
    SubirMaterialTallerView,
    TallerEscuelaViewSet,
    TallerPublicoView,
)

router = SimpleRouter()
router.register("escuela/talleres", TallerEscuelaViewSet, basename="escuela-taller")
router.register("escuela/talleres-lecciones", LeccionEscuelaViewSet, basename="escuela-taller-leccion")
router.register("escuela/talleres-materiales", MaterialEscuelaViewSet, basename="escuela-taller-material")
router.register("escuela/talleres-packs", PackEscuelaViewSet, basename="escuela-taller-pack")
router.register("escuela/talleres-accesos", AccesoEscuelaViewSet, basename="escuela-taller-acceso")
router.register("escuela/talleres-solicitudes", SolicitudEscuelaViewSet, basename="escuela-taller-solicitud")

urlpatterns = [
    path("publico/talleres/", CatalogoView.as_view(), name="talleres-catalogo"),
    path("publico/talleres/<slug:slug>/", TallerPublicoView.as_view(), name="taller-publico"),
    path("publico/packs/<slug:slug>/", PackPublicoView.as_view(), name="pack-publico"),
    path("publico/escuelas/<slug:slug>/solicitudes-talleres/", SolicitarView.as_view(), name="taller-solicitar"),
    path("talleres/mios/", MisTalleresView.as_view(), name="mis-talleres"),
    path("talleres/mios/<slug:slug>/", MiTallerView.as_view(), name="mi-taller"),
    path("talleres/materiales/<int:material_id>/archivo/", MaterialAlumnaView.as_view(), name="taller-material-archivo"),
    path("escuela/talleres-archivos/", SubirMaterialTallerView.as_view(), name="taller-subir-material"),
    *router.urls,
]
