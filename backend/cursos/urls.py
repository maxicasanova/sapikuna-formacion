from django.urls import path

from .views import EdicionPublicaView

urlpatterns = [
    path("ediciones/<slug:slug>/", EdicionPublicaView.as_view(), name="edicion-publica"),
]
