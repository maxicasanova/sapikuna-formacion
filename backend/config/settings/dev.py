from .base import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = ["*"]
CSRF_TRUSTED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8080"]

# En dev se usa el LOGGING de base.py: el aviso por email solo actúa con
# DEBUG=False y ALERTAS_EMAILS configurado, así que acá no manda nada.
