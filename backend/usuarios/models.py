from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models


class UsuarioManager(BaseUserManager):
    """El email es el identificador de login (no hay username)."""

    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError("El email es obligatorio.")
        usuario = self.model(email=self.normalizar_email(email), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    @staticmethod
    def normalizar_email(email):
        return (email or "").strip().lower()

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._crear(email, password, **extra)

    def get_by_natural_key(self, email):
        return self.get(email=self.normalizar_email(email))


class Usuario(AbstractUser):
    username = None
    email = models.EmailField("email", unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        nombre = self.get_full_name()
        return f"{nombre} <{self.email}>" if nombre else self.email


class EmailConfirmado(models.Model):
    """Existe si la persona demostró que el email de la cuenta es suyo (ver email_confirmado.py)."""

    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name="email_confirmado")
    # Cuál se confirmó: si después le cambian el email, hay que confirmar el nuevo.
    email = models.EmailField()
    confirmado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "email confirmado"
        verbose_name_plural = "emails confirmados"

    def __str__(self):
        return f"{self.email} (confirmado)"
