"""Frena el arranque con DEBUG=False si algún secreto quedó en su valor de ejemplo."""
from django.conf import settings
from django.core.checks import Error, register

PLACEHOLDER_SECRET_KEY = "changeme-generate-with-python-secrets"
PLACEHOLDER_POSTGRES_PASSWORD = "changeme"


@register()
def verificar_secretos_no_son_placeholders(app_configs, **kwargs):
    if settings.DEBUG:
        return []
    errores = []
    if settings.SECRET_KEY == PLACEHOLDER_SECRET_KEY:
        errores.append(
            Error(
                "DJANGO_SECRET_KEY sigue en el valor de ejemplo de .env.example.",
                hint='Generá uno con: python -c "import secrets; print(secrets.token_urlsafe(50))"',
                id="core.E001",
            )
        )
    if settings.DATABASES["default"].get("PASSWORD") == PLACEHOLDER_POSTGRES_PASSWORD:
        errores.append(
            Error(
                "POSTGRES_PASSWORD sigue en el valor de ejemplo ('changeme').",
                hint="Poné el valor real en .env y recreá el contenedor (docker compose up -d).",
                id="core.E002",
            )
        )
    return errores
