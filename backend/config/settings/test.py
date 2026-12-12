"""Settings de la suite de tests: dev + emails en memoria y Celery sincrónico."""
from .dev import *  # noqa: F401,F403

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Los archivos subidos en los tests van a una carpeta temporal, nunca al repo.
import tempfile  # noqa: E402

MEDIA_ROOT = tempfile.mkdtemp(prefix="sapikuna-media-tests-")
