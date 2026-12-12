from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import ClaseEscuelaViewSet, EdicionesCampusView, MaterialEscuelaViewSet, MiFormacionView, ModuloEscuelaViewSet

router = SimpleRouter()
router.register("escuela/campus/modulos", ModuloEscuelaViewSet, basename="campus-modulo")
router.register("escuela/campus/materiales", MaterialEscuelaViewSet, basename="campus-material")
router.register("escuela/campus/clases", ClaseEscuelaViewSet, basename="campus-clase")

urlpatterns = [
    path("escuela/campus/ediciones/", EdicionesCampusView.as_view(), name="campus-ediciones"),
    path("campus/ediciones/<int:edicion_id>/", MiFormacionView.as_view(), name="mi-formacion"),
    *router.urls,
]
