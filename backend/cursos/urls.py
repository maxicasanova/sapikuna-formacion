from django.urls import path

from arrepentimientos.views import ArrepentimientoView

from .views import EdicionPublicaView, PortadaView

urlpatterns = [
    path("ediciones/<slug:slug>/", EdicionPublicaView.as_view(), name="edicion-publica"),
    path("escuelas/<slug:slug>/portada/", PortadaView.as_view(), name="portada"),
    path("arrepentimiento/", ArrepentimientoView.as_view(), name="arrepentimiento"),
]
