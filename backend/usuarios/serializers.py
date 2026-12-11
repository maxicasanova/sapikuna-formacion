from django.contrib.auth import password_validation
from rest_framework import serializers

from .models import Usuario, UsuarioManager
from .permisos_expuestos import PERMISOS_EXPUESTOS


class UsuarioSerializer(serializers.ModelSerializer):
    permisos = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = ["id", "email", "first_name", "last_name", "is_staff", "permisos"]
        read_only_fields = fields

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
        return Usuario.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
