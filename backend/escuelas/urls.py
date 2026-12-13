from django.urls import path

from .views import DatosEscuelaView, PaginaEscuelaPublicaView, PaginaEscuelaView

urlpatterns = [
    path("escuela/datos/", DatosEscuelaView.as_view(), name="escuela-datos"),
    path("escuela/pagina/", PaginaEscuelaView.as_view(), name="escuela-pagina"),
    path(
        "publico/escuelas/<slug:slug>/institucional/",
        PaginaEscuelaPublicaView.as_view(),
        name="escuela-pagina-publica",
    ),
]
