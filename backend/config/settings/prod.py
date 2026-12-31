from decouple import Csv, config

from .base import *  # noqa: F401,F403
from .base import MIDDLEWARE, REST_FRAMEWORK

DEBUG = False

# En producción las rutas de docs de la API ni se registran (404 real).
EXPONER_DOCS_API = False

ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", cast=Csv())

MIDDLEWARE = [MIDDLEWARE[0], "whitenoise.middleware.WhiteNoiseMiddleware", *MIDDLEWARE[1:]]

# nginx termina TLS y reenvía X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# 5 intentos por minuto por IP en login y registro.
# NUM_PROXIES: delante del backend hay 2 proxies (nginx del servidor + nginx
# del contenedor frontend). Con esto DRF toma la IP real del cliente desde
# X-Forwarded-For en vez de confiar en un valor que puede mandar cualquiera.
# Requiere que el nginx del servidor setee X-Forwarded-For $remote_addr (ver README).
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {"auth": "5/min"},
    "NUM_PROXIES": config("NUM_PROXIES", default=2, cast=int),
}

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
