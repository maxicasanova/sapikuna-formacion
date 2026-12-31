from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import AnotarseView, InteresadaPanelViewSet, ResidenciaPanelViewSet, ResidenciasPublicasView

router = SimpleRouter()
router.register("escuela/interesadas", InteresadaPanelViewSet, basename="panel-interesada")
router.register("escuela/residencias", ResidenciaPanelViewSet, basename="panel-residencia")

urlpatterns = [
    path("publico/escuelas/<slug:slug>/residencias/", ResidenciasPublicasView.as_view(), name="residencias-publicas"),
    path("publico/escuelas/<slug:slug>/interesadas/", AnotarseView.as_view(), name="anotarse"),
    *router.urls,
]
