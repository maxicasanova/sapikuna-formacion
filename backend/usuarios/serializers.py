from django.contrib.auth import password_validation
from django.db import IntegrityError, transaction
from rest_framework import serializers

from core.exceptions import ErrorDeNegocio

from .email_confirmado import esta_confirmado
from .models import Usuario, UsuarioManager
from .permisos_expuestos import PERMISOS_EXPUESTOS


class UsuarioSerializer(serializers.ModelSerializer):
    permisos = serializers.SerializerMethodField()
    email_confirmado = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = ["id", "email", "first_name", "last_name", "is_staff", "is_superuser", "email_confirmado", "permisos"]
        read_only_fields = fields

    def get_email_confirmado(self, obj):
        return esta_confirmado(obj)

    def get_permisos(self, obj):
        """{"puede_<accion>": bool} para cada permiso expuesto (el codename ya empieza con puede_)."""
        return {
            codename.split(".", 1)[1]: obj.has_perm(codename) for codename in PERMISOS_EXPUESTOS
        }


class RegistroSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    # En un solo renglón: el nombre aparece en emails que lee la escuela.
    def validate_first_name(self, value):
        return " ".join(value.split())

    def validate_last_name(self, value):
        return " ".join(value.split())

    def validate_email(self, value):
        email = UsuarioManager.normalizar_email(value)
        if Usuario.objects.filter(email=email).exists():
            raise serializers.ValidationError("Ya existe una cuenta con este email.", code="email_existente")
        return email

    def validate(self, attrs):
        candidato = Usuario(email=attrs["email"], first_name=attrs["first_name"], last_name=attrs["last_name"])
        password_validation.validate_password(attrs["password"], user=candidato)
        return attrs

    def create(self, validated_data):
        # Dos registros simultáneos con el mismo email pasan validate_email a
        # la vez; el constraint unique de la base decide y acá se traduce a 409.
        try:
            with transaction.atomic():
                return Usuario.objects.create_user(**validated_data)
        except IntegrityError:
            raise ErrorDeNegocio("Ya existe una cuenta con este email.", code="email_existente")


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class OlvideContrasenaSerializer(serializers.Serializer):
    email = serializers.EmailField()


class RestablecerContrasenaSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)


class ConfirmarEmailSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=1000)
