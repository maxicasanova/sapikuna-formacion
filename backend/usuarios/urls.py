from django.urls import path

from .views import (
    ConfirmarEmailView,
    CsrfView,
    GoogleConfigView,
    GoogleLoginView,
    LoginView,
    LogoutView,
    MeView,
    OlvideContrasenaView,
    ReenviarConfirmacionView,
    RegistroView,
    RestablecerContrasenaView,
)

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("registro/", RegistroView.as_view(), name="auth-registro"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("google/", GoogleConfigView.as_view(), name="auth-google"),
    path("google/login/", GoogleLoginView.as_view(), name="auth-google-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("contrasena/olvide/", OlvideContrasenaView.as_view(), name="auth-olvide"),
    path("contrasena/restablecer/", RestablecerContrasenaView.as_view(), name="auth-restablecer"),
    path("email/confirmar/", ConfirmarEmailView.as_view(), name="auth-confirmar-email"),
    path("email/reenviar/", ReenviarConfirmacionView.as_view(), name="auth-reenviar-confirmacion"),
]
