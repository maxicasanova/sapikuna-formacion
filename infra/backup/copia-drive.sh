#!/bin/sh
# Copia los backups de la base a Google Drive, CIFRADOS con rclone crypt
# (nombres y contenido: en Drive no se puede leer nada sin la contraseña).
# Corre en el servicio `backup-drive` (imagen oficial rclone/rclone, sin root,
# volumen de backups en solo lectura). Ver docs/backups.md.
#
# La configuración de rclone llega por variables de entorno
# (RCLONE_CONFIG_DRIVE_* y RCLONE_CONFIG_CIFRADO_*, desde .env.backup-drive):
# no hay archivo de configuración ni credenciales en el repo.
#
# Variables propias: BACKUP_DIR (default /var/lib/postgresql/dumps),
# DRIVE_DIAS_RETENCION (default 90), DRIVE_INTERVALO_SEGUNDOS (default 21600)
# y DRIVE_UNA_VEZ=1 para correr una vez y salir (CI o una copia a mano).
set -u

DIR="${BACKUP_DIR:-/var/lib/postgresql/dumps}"
RETENCION="${DRIVE_DIAS_RETENCION:-90}"
INTERVALO="${DRIVE_INTERVALO_SEGUNDOS:-21600}"

if [ -z "${RCLONE_CONFIG_DRIVE_TYPE:-}" ] || [ -z "${RCLONE_CONFIG_CIFRADO_PASSWORD:-}" ]; then
  echo "[drive] copia a Drive sin configurar (falta .env.backup-drive): no se copia nada."
  if [ "${DRIVE_UNA_VEZ:-0}" = "1" ]; then exit 1; fi
  # Sin configuración no hay nada que hacer; no reiniciar en loop.
  while true; do sleep 86400; done
fi

copiar() {
  # Solo backups terminados (*.dump), nunca temporales. --ignore-existing:
  # un backup ya subido no se vuelve a subir ni se pisa.
  if ! rclone copy "$DIR" cifrado: --include "*.dump" --ignore-existing --stats-one-line -v 2>&1 | sed 's/^/[drive] /'; then
    echo "[drive] ERROR: falló la copia a Drive." >&2
    return 1
  fi
  # Verifica que todo lo local esté en Drive (tamaño; crypt no tiene hashes).
  if ! rclone check "$DIR" cifrado: --include "*.dump" --one-way --size-only 2>&1 | sed 's/^/[drive] /'; then
    echo "[drive] ERROR: hay backups locales que no están en Drive." >&2
    return 1
  fi
  # En Drive se guardan más días que en el servidor.
  rclone delete cifrado: --min-age "${RETENCION}d" -v 2>&1 | sed 's/^/[drive] /'
  echo "[drive] OK: backups copiados y verificados ($(date -u +%Y-%m-%dT%H:%MZ))."
  return 0
}

if [ "${DRIVE_UNA_VEZ:-0}" = "1" ]; then
  copiar
  exit $?
fi

while true; do
  copiar || true
  sleep "$INTERVALO"
done
