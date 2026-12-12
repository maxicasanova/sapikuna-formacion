from django.urls import path

from .views import (
    CsrfView,
    LoginView,
    LogoutView,
    MeView,
    OlvideContrasenaView,
    RegistroView,
    RestablecerContrasenaView,
)

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("registro/", RegistroView.as_view(), name="auth-registro"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("contrasena/olvide/", OlvideContrasenaView.as_view(), name="auth-olvide"),
    path("contrasena/restablecer/", RestablecerContrasenaView.as_view(), name="auth-restablecer"),
]
