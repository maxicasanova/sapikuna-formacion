from django.urls import path

from .views import DatosEscuelaView

urlpatterns = [path("escuela/datos/", DatosEscuelaView.as_view(), name="escuela-datos")]
