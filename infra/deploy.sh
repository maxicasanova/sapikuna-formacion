#!/bin/sh
# Deploy a producción. Producción corre SIEMPRE una versión de `main`, marcada
# con un tag (v0.x.y antes de la versión estable, v1.0.0 en adelante): nunca `dev`, nunca una rama de tarea, nunca
# cambios sin commitear. Ver CLAUDE.md ("Producción") y docs/produccion.md.
#
# Uso, en el servidor, desde la carpeta del repo:
#   infra/deploy.sh v0.1.0
#
# Pasos: verifica la versión, hace un backup de la base, deja el repo en ese
# tag y reconstruye los contenedores (las migraciones las aplica el entrypoint).
# Volver atrás = correrlo con el tag anterior (una migración nueva no se deshace
# sola: si la hubo, ver docs/backups.md para restaurar el backup de este paso).
set -eu

tag="${1:-}"
if [ -z "$tag" ]; then
  echo "[deploy] Uso: infra/deploy.sh <tag>  (un tag de main, ej. v0.1.0)" >&2
  exit 1
fi

# Solo nombres de versión: v0.1.0, v1.2.3 (con un sufijo opcional, ej. v0.1.0-2).
# Así no entra una expresión de git como "v1.0.0~1" (otro commit que no es el tag).
case "$tag" in
  v[0-9]*.[0-9]*.[0-9]*) ;;
  *) echo "[deploy] ERROR: $tag no es un nombre de versión (vX.Y.Z)." >&2; exit 1 ;;
esac
case "$tag" in
  *[!0-9A-Za-z.-]*) echo "[deploy] ERROR: $tag tiene caracteres no válidos." >&2; exit 1 ;;
esac

cd "$(dirname "$0")/.."

# docker compose lo toma solo: en el servidor montaría el código y correría los
# servidores de desarrollo. Ver README.md.
if [ -e docker-compose.override.yml ]; then
  echo "[deploy] ERROR: existe docker-compose.override.yml (es solo para desarrollo). Sacarlo del servidor." >&2
  exit 1
fi

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "[deploy] ERROR: hay cambios sin commitear en el servidor. Producción solo corre código de main." >&2
  git status --short --untracked-files=no >&2
  exit 1
fi

if ! git fetch --quiet --tags origin main; then
  echo "[deploy] ERROR: no se pudo leer el origen. ¿Está subido el .bundle? ¿Se movió un tag que ya existía? Ver docs/produccion.md." >&2
  exit 1
fi
if ! git show-ref --quiet --verify "refs/tags/$tag"; then
  echo "[deploy] ERROR: no existe el tag $tag." >&2
  exit 1
fi
if ! git merge-base --is-ancestor "refs/tags/$tag" origin/main; then
  echo "[deploy] ERROR: $tag no está en main. Producción solo corre versiones mergeadas a main." >&2
  exit 1
fi

echo "[deploy] Backup de la base antes de desplegar…"
if ! docker compose run --rm -e BACKUP_UNA_VEZ=1 backup sh /usr/local/bin/backup.sh; then
  echo "[deploy] ERROR: el backup falló; no se despliega." >&2
  exit 1
fi

anterior="$(git describe --tags --always)"
git -c advice.detachedHead=false checkout --quiet "refs/tags/$tag"
echo "[deploy] $anterior → $tag"

if ! docker compose up -d --build --remove-orphans; then
  echo "[deploy] ERROR: falló el build o el arranque con $tag. Para volver: infra/deploy.sh $anterior" >&2
  exit 1
fi
echo "[deploy] Listo. Revisar que las migraciones quedaron aplicadas:"
echo "         docker compose logs --tail=50 backend"
