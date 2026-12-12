from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import AnotarseView, InteresadaPanelViewSet

router = SimpleRouter()
router.register("escuela/interesadas", InteresadaPanelViewSet, basename="panel-interesada")

urlpatterns = [
    path("publico/escuelas/<slug:slug>/interesadas/", AnotarseView.as_view(), name="anotarse"),
    *router.urls,
]
