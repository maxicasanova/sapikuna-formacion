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

cd "$(dirname "$0")/.."

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "[deploy] ERROR: hay cambios sin commitear en el servidor. Producción solo corre código de main." >&2
  git status --short --untracked-files=no >&2
  exit 1
fi

git fetch --quiet --tags origin main
if ! git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null; then
  echo "[deploy] ERROR: no existe el tag $tag." >&2
  exit 1
fi
if ! git merge-base --is-ancestor "refs/tags/$tag" origin/main; then
  echo "[deploy] ERROR: $tag no está en main. Producción solo corre versiones mergeadas a main." >&2
  exit 1
fi

echo "[deploy] Backup de la base antes de desplegar…"
if ! docker compose run --rm -e BACKUP_UNA_VEZ=1 backup; then
  echo "[deploy] ERROR: el backup falló; no se despliega." >&2
  exit 1
fi

anterior="$(git describe --tags --always)"
git -c advice.detachedHead=false checkout --quiet "refs/tags/$tag"
echo "[deploy] $anterior → $tag"

docker compose up -d --build
echo "[deploy] Listo. Revisar que las migraciones quedaron aplicadas:"
echo "         docker compose logs --tail=50 backend"
