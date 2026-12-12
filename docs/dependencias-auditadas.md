# Dependencias auditadas

Registro de cada dependencia agregada o cambiada, según el skill `dependency-security-check`.

## kombu 5.6.2 — 2026-12-11
- **Tipo**: Python (transitiva de `celery==5.4.0`, ahora fijada explícitamente)
- **Motivo**: sin pin, pip instalaba kombu 5.7.0, que exige `redis>=6.1` y aborta con `VersionMismatch` frente a `redis==5.2.1`: el worker y el beat de Celery no podían conectarse a Redis (emails y vencimiento de reservas no corrían). Detectado por el CI del bloque 5.
- **Alternativa descartada**: subir `redis` a 6.x (cambio mayor que además afecta a `django-redis`).
- **Resultado auditoría CVE**: `pip-audit` sobre `requirements/base.txt` + `prod.txt`, en el CI (el entorno local no tiene red a PyPI).
- **Antigüedad de la versión**: publicada el 29/12/2025 (casi un año).
- **Repo verificado**: sí — https://github.com/celery/kombu (mismo proyecto que mantiene Celery).
- **Changelog presente**: sí — 5.6.2 incluye "Fix credential_provider compatibility with redis-py < 5.3.0".
- **Lockfile con hashes**: pendiente (el proyecto todavía no usa `pip-compile --generate-hashes`).
- **Decisión**: en espera de confirmación del usuario.
