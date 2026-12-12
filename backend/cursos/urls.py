from django.urls import path

from arrepentimientos.views import ArrepentimientoView

from .views import EdicionPublicaView

urlpatterns = [
    path("ediciones/<slug:slug>/", EdicionPublicaView.as_view(), name="edicion-publica"),
    path("arrepentimiento/", ArrepentimientoView.as_view(), name="arrepentimiento"),
]
