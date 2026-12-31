from django.urls import path

from .views import FotoPublicaView, SubirFotoView, SubirMaterialView

urlpatterns = [
    path("escuela/archivos/fotos/", SubirFotoView.as_view(), name="subir-foto"),
    path("escuela/archivos/material/", SubirMaterialView.as_view(), name="subir-material"),
    path("publico/fotos/<uuid:archivo_id>/", FotoPublicaView.as_view(), name="foto-publica"),
]
