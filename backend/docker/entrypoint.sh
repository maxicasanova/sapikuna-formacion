#!/bin/sh
# Entrypoint compartido por backend, worker y beat (misma imagen).
#
# Corre las migraciones pendientes ANTES de arrancar el proceso real, para que
# ningún contenedor sirva requests contra una base desactualizada (bug real de
# TuClub: pytest migra su propia base efímera y nunca detecta una migración sin
# aplicar en la base persistente). set -e: si migrate falla, el servidor no
# arranca y el error queda visible en `docker compose logs`.
set -e

# Solo el backend migra. worker y beat (celery) comparten la imagen pero no
# migran: si los tres corrieran migrate a la vez sobre una base vacía (primer
# deploy) chocarían entre sí.
if [ "$1" != "celery" ]; then
    echo "[entrypoint] Aplicando migraciones pendientes..."
    python manage.py migrate --noinput
    echo "[entrypoint] Migraciones al día."
fi

# En prod/stage el servicio backend (cuyo comando de compose es
# `python manage.py runserver ...`) corre siempre con gunicorn. Se chequea
# también "$1" = "python" para no pisar el comando de worker/beat (celery).
if [ "$1" = "python" ] && { [ "$DJANGO_SETTINGS_MODULE" = "config.settings.prod" ] || [ "$DJANGO_SETTINGS_MODULE" = "config.settings.stage" ]; }; then
    echo "[entrypoint] Recolectando static files..."
    python manage.py collectstatic --noinput

    GUNICORN_WORKERS="${GUNICORN_WORKERS:-3}"
    GUNICORN_TIMEOUT="${GUNICORN_TIMEOUT:-30}"
    echo "[entrypoint] Arrancando gunicorn (workers=$GUNICORN_WORKERS, timeout=${GUNICORN_TIMEOUT}s)."
    exec gunicorn config.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers "$GUNICORN_WORKERS" \
        --timeout "$GUNICORN_TIMEOUT" \
        --access-logfile - \
        --error-logfile -
fi

echo "[entrypoint] Arrancando: $*"
exec "$@"
