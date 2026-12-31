from pathlib import Path

from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("DJANGO_SECRET_KEY")

# Nombre visible de la plataforma en emails y docs de la API.
NOMBRE_PLATAFORMA = config("NOMBRE_PLATAFORMA", default="Sapikuna Formación")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    # Terceros
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    # Proyecto
    "core",
    "usuarios",
    "escuelas",
    "cursos",
    "inscripciones",
    "pagos",
    "arrepentimientos",
    "campus",
    "archivos",
    "interesadas",
    "talleres",
    "notificaciones",
    "actividades",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("POSTGRES_DB", default="plataforma_db"),
        "USER": config("POSTGRES_USER", default="plataforma"),
        "PASSWORD": config("POSTGRES_PASSWORD", default="changeme"),
        "HOST": config("POSTGRES_HOST", default="db"),
        "PORT": config("POSTGRES_PORT", default="5432"),
    }
}

AUTH_USER_MODEL = "usuarios.Usuario"

# El link de "olvidé mi contraseña" vence a las 2 horas.
PASSWORD_RESET_TIMEOUT = 2 * 60 * 60

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-ar"
TIME_ZONE = "America/Argentina/Buenos_Aires"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Archivos subidos desde el panel (volumen `media`). Sin MEDIA_URL a propósito:
# nunca se sirven directo, siempre por una vista que decide quién los ve
# (archivos/views.py). Ver docs/archivos.md.
MEDIA_ROOT = config("MEDIA_ROOT", default=str(BASE_DIR / "media"))
FILE_UPLOAD_PERMISSIONS = 0o644
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o755

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── Sesión y CSRF ─────────────────────────────────────────────────────────────
# Autenticación por sesión de Django (cookie HttpOnly) + CSRF, nunca tokens en
# localStorage (lección ADC-22 de TuClub). El SPA y la API comparten dominio.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14  # 14 días
# El frontend lee la cookie csrftoken para mandarla en X-CSRFToken.
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
# Un rechazo por CSRF responde JSON con {"code","detail"}, no la página HTML de Django.
CSRF_FAILURE_VIEW = "core.views.csrf_rechazado"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ("rest_framework.authentication.SessionAuthentication",),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardPagination",
    "PAGE_SIZE": 50,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "core.exceptions.handler_con_codigo",
    # "auth" aplica a login y registro. Permisivo en dev; prod.py lo endurece.
    "DEFAULT_THROTTLE_RATES": {"auth": "1000/min"},
}

# /api/schema/ y /api/docs/ (config/urls.py): expuestas (con login) salvo en
# producción, donde ni se registran. prod.py lo pisa a False; stage.py a True.
EXPONER_DOCS_API = True

SPECTACULAR_SETTINGS = {
    "TITLE": f"{NOMBRE_PLATAFORMA} API",
    "DESCRIPTION": "API de la plataforma educativa. Autenticación por sesión + CSRF.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
}

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config("REDIS_URL", default="redis://redis:6379/1"),
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    }
}

CELERY_BROKER_URL = config("CELERY_BROKER_URL", default="redis://redis:6379/0")
CELERY_RESULT_BACKEND = config("CELERY_RESULT_BACKEND", default="redis://redis:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
from celery.schedules import crontab  # noqa: E402

CELERY_BEAT_SCHEDULE = {
    "expirar-reservas-vencidas": {
        "task": "pagos.tasks.expirar_reservas_vencidas",
        "schedule": 300.0,  # cada 5 minutos
    },
    "revisar-backups": {
        "task": "core.tasks.revisar_backups",
        "schedule": crontab(hour=11, minute=0),
    },
    "limpiar-archivos-huerfanos": {
        "task": "archivos.tasks.limpiar_archivos_huerfanos",
        "schedule": crontab(hour=4, minute=30),
    },
    # Actividades de módulos que se habilitan ese día.
    "anunciar-actividades": {
        "task": "actividades.tasks.anunciar_actividades",
        "schedule": crontab(hour=8, minute=0),
    },
    # Un solo email por día a la escuela, no uno por entrega.
    "resumir-entregas": {
        "task": "actividades.tasks.resumir_entregas",
        "schedule": crontab(hour=19, minute=0),
    },
    "borrar-notificaciones-viejas": {
        "task": "notificaciones.tasks.borrar_notificaciones_viejas",
        "schedule": crontab(hour=4, minute=45),
    },
    "recordar-vencimientos-de-cuotas": {
        "task": "pagos.tasks.recordar_vencimientos_de_cuotas",
        # Todos los días a las 10 (hora de Argentina, CELERY_TIMEZONE).
        "schedule": crontab(hour=10, minute=0),
    },
}

EMAIL_BACKEND = config("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
# Un SMTP colgado no puede bloquear un worker de Celery para siempre.
EMAIL_TIMEOUT = config("EMAIL_TIMEOUT", default=20, cast=int)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-responder@localhost")

# Avisos de errores (core/alertas.py): a quién le llega un email cuando algo
# falla en producción. ALERTAS_EMAILS=persona@ejemplo.com,otra@ejemplo.com
ADMINS = [(email.strip(), email.strip()) for email in config("ALERTAS_EMAILS", default="").split(",") if email.strip()]
SERVER_EMAIL = DEFAULT_FROM_EMAIL
# Los reportes de error no muestran la cookie de sesión ni la de CSRF.
DEFAULT_EXCEPTION_REPORTER_FILTER = "core.alertas.FiltroDeReporte"
EMAIL_SUBJECT_PREFIX = "[Plataforma] "

# Carpeta de backups montada en el worker (solo lectura) para revisarlos.
BACKUPS_DIR = config("BACKUPS_DIR", default="/backups/dumps")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"solo_produccion": {"()": "django.utils.log.RequireDebugFalse"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
        # Errores (nivel ERROR) por email a ADMINS; el mismo error, como mucho
        # una vez cada 15 minutos. Sin ADMINS configurado no manda nada.
        "alerta_email": {
            "class": "core.alertas.AlertaPorEmailHandler",
            "level": "ERROR",
            "filters": ["solo_produccion"],
        },
        "nada": {"class": "logging.NullHandler"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        # Reemplaza el mail_admins por defecto de Django (sin límite de repetición)
        # por el aviso propio, para todos los loggers de Django.
        "django": {"handlers": ["console", "alerta_email"], "level": "INFO", "propagate": False},
        # Bots que prueban dominios falsos (Host inválido): ruido, no un error nuestro.
        "django.security.DisallowedHost": {"handlers": ["nada"], "propagate": False},
        # 500 del servidor
        "django.request": {"handlers": ["console", "alerta_email"], "level": "ERROR", "propagate": False},
        # Tareas de Celery que fallan (emails, vencimientos, backups)
        "celery.app.trace": {"handlers": ["alerta_email"], "level": "ERROR", "propagate": True},
        # Errores propios: webhook de Mercado Pago, pagos con monto distinto, emails que no se encolan…
        **{
            app: {"handlers": ["alerta_email"], "level": "ERROR", "propagate": True}
            for app in (
                "core", "usuarios", "escuelas", "cursos", "inscripciones",
                "pagos", "arrepentimientos", "campus", "archivos", "interesadas",
                "talleres",
            )
        },
    },
}

# URL pública del frontend (links en emails, back_urls de Mercado Pago).
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:5173")

# "Iniciar sesión con Google" (Google Identity Services). Vacío: el botón no se
# muestra y el endpoint responde 404. El ID de cliente no es secreto; el secreto
# del cliente no se usa.
GOOGLE_CLIENT_ID = config("GOOGLE_CLIENT_ID", default="")
# URL pública por la que Mercado Pago llega al backend (notification_url del webhook).
# En producción es el mismo dominio que el frontend.
BACKEND_PUBLIC_URL = config("BACKEND_PUBLIC_URL", default=FRONTEND_URL)
