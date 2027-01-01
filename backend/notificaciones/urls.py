from django.urls import path

from .views import LeerNotificacionesView, NotificacionesView

urlpatterns = [
    path("notificaciones/", NotificacionesView.as_view(), name="notificaciones"),
    path("notificaciones/leer/", LeerNotificacionesView.as_view(), name="notificaciones-leer"),
]
