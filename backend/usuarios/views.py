from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, SimpleRateThrottle
from rest_framework.views import APIView

from core.exceptions import ErrorDeNegocio

from . import contrasena, email_confirmado, google
from .serializers import (
    ConfirmarEmailSerializer,
    LoginSerializer,
    OlvideContrasenaSerializer,
    RegistroSerializer,
    RestablecerContrasenaSerializer,
    UsuarioSerializer,
)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Setea la cookie csrftoken. El frontend la llama al arrancar."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"detail": "ok"})


# csrf_protect explícito: DRF solo exige CSRF a usuarios ya autenticados por
# sesión, pero login y registro también lo necesitan (evita "login CSRF").
@method_decorator(csrf_protect, name="dispatch")
class RegistroView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        email_confirmado.mandar_link(usuario)
        return Response(UsuarioSerializer(usuario).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = authenticate(
            request,
            username=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        if usuario is None:
            raise ErrorDeNegocio(
                "Email o contraseña incorrectos.", code="credenciales_invalidas", status_code=400
            )
        login(request, usuario)
        return Response(UsuarioSerializer(usuario).data)


class GoogleConfigView(APIView):
    """GET auth/google/: si está habilitado y el ID de cliente (público) para el botón."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"habilitado": google.habilitado(), "client_id": settings.GOOGLE_CLIENT_ID or None})


@method_decorator(csrf_protect, name="dispatch")
class GoogleLoginView(APIView):
    """POST auth/google/login/ {credential}: el ID token que devuelve el botón de Google."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        usuario, cuenta_nueva = google.usuario_desde_google(request.data.get("credential"))
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        return Response(
            UsuarioSerializer(usuario).data, status=status.HTTP_201_CREATED if cuenta_nueva else status.HTTP_200_OK
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)


class LimiteContrasena(SimpleRateThrottle):
    """Por IP, separado del login. La tasa vive acá para no depender de
    DEFAULT_THROTTLE_RATES (prod.py lo reemplaza entero)."""

    scope = "contrasena"
    rate = "10/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


RESPUESTA_OLVIDE = "Si hay una cuenta con ese email, te mandamos un link para elegir una contraseña nueva."


@method_decorator(csrf_protect, name="dispatch")
class OlvideContrasenaView(APIView):
    """POST auth/contrasena/olvide/ {email}. Misma respuesta exista o no la cuenta."""

    permission_classes = [AllowAny]
    throttle_classes = [LimiteContrasena]

    def post(self, request):
        entrada = OlvideContrasenaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        contrasena.pedir_restablecimiento(entrada.validated_data["email"])
        return Response({"detail": RESPUESTA_OLVIDE})


@method_decorator(csrf_protect, name="dispatch")
class RestablecerContrasenaView(APIView):
    """POST auth/contrasena/restablecer/ {uid, token, password}."""

    permission_classes = [AllowAny]
    throttle_classes = [LimiteContrasena]

    def post(self, request):
        entrada = RestablecerContrasenaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        try:
            contrasena.restablecer(datos["uid"], datos["token"], datos["password"])
        except DjangoValidationError as error:
            raise serializers.ValidationError({"password": list(error.messages)})
        return Response({"detail": "Listo, ya podés iniciar sesión con tu contraseña nueva."})


class ConfirmarEmailView(APIView):
    """POST auth/email/confirmar/ {token}. Con la sesión de esa cuenta abierta."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [LimiteContrasena]

    def post(self, request):
        entrada = ConfirmarEmailSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        email_confirmado.confirmar_con_token(request.user, entrada.validated_data["token"])
        return Response({"detail": "Listo, tu email quedó confirmado."})


class ReenviarConfirmacionView(APIView):
    """POST auth/email/reenviar/: manda otro link a la propia cuenta."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if email_confirmado.esta_confirmado(request.user):
            return Response({"detail": "Tu email ya estaba confirmado."})
        if not email_confirmado.mandar_link(request.user):
            raise ErrorDeNegocio(
                "Ya te mandamos varios links. Revisá tu correo o probá en una hora.", code="demasiados_links", status_code=429
            )
        return Response({"detail": "Te mandamos un link nuevo. Revisá tu correo."})
