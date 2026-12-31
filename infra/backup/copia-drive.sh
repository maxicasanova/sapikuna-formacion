#!/bin/sh
# Copia los backups de la base a Google Drive, CIFRADOS con rclone crypt
# (nombres y contenido: en Drive no se puede leer nada sin la contraseña).
# Corre en el servicio `backup-drive` (imagen oficial rclone/rclone, sin root).
# Lee los backups y solo escribe su estado en estado/drive.txt. Ver docs/backups.md.
#
# La configuración de rclone llega por variables de entorno
# (RCLONE_CONFIG_DRIVE_* y RCLONE_CONFIG_CIFRADO_*, desde .env.backup-drive):
# no hay archivo de configuración ni credenciales en el repo.
#
# También copia los archivos subidos desde el panel (fotos y material, volumen
# `media` montado en solo lectura en MEDIA_DIR, default /media) a la carpeta
# "archivos" del mismo remoto cifrado. Esos no tienen retención: cada archivo
# tiene nombre único y no cambia, así que solo se suben los nuevos.
#
# Variables propias: BACKUP_DIR (default /var/lib/postgresql/dumps),
# DRIVE_DIAS_RETENCION (default 90), DRIVE_INTERVALO_SEGUNDOS (default 21600)
# DRIVE_MINIMO_ARCHIVOS (default 7: la retención nunca deja menos en Drive)
# y DRIVE_UNA_VEZ=1 para correr una vez y salir (CI o una copia a mano).
set -u

DIR="${BACKUP_DIR:-/var/lib/postgresql/dumps}"
MEDIA="${MEDIA_DIR:-/media}"
# Estado para la alerta diaria del worker (core/alertas.py): OK, ERROR o SIN_CONFIGURAR.
ESTADO="${DRIVE_ESTADO:-$(dirname "$DIR")/estado/drive.txt}"
mkdir -p "$(dirname "$ESTADO")" 2>/dev/null || true
informar() { echo "$1 $(date -u +%Y-%m-%dT%H:%MZ)" > "$ESTADO" 2>/dev/null || true; }
RETENCION="${DRIVE_DIAS_RETENCION:-90}"
INTERVALO="${DRIVE_INTERVALO_SEGUNDOS:-21600}"

if [ -z "${RCLONE_CONFIG_DRIVE_TYPE:-}" ] || [ -z "${RCLONE_CONFIG_CIFRADO_PASSWORD:-}" ]; then
  echo "[drive] copia a Drive sin configurar (falta .env.backup-drive): no se copia nada."
  informar "SIN_CONFIGURAR"
  if [ "${DRIVE_UNA_VEZ:-0}" = "1" ]; then exit 1; fi
  # Sin configuración no hay nada que hacer; no reiniciar en loop.
  while true; do sleep 86400; done
fi

MINIMO_EN_DRIVE="${DRIVE_MINIMO_ARCHIVOS:-7}"
REGISTRO=/tmp/rclone-ultimo.log

# Corre rclone, muestra su salida con el prefijo [drive] y devuelve SU código
# de salida (en una tubería `rclone | sed` el código sería el de sed: un
# error de rclone pasaría como OK).
correr() {
  rclone "$@" > "$REGISTRO" 2>&1
  codigo=$?
  sed 's/^/[drive] /' "$REGISTRO"
  return $codigo
}

copiar() {
  # Solo backups terminados (*.dump), nunca temporales. --ignore-existing:
  # un backup ya subido no se vuelve a subir ni se pisa.
  if ! correr copy "$DIR" cifrado: --include "*.dump" --ignore-existing --stats-one-line -v; then
    echo "[drive] ERROR: falló la copia a Drive (¿token vencido o revocado? ver docs/backups.md)." >&2
    informar "ERROR: falló la copia (¿permiso de Google vencido o revocado?)"
    return 1
  fi
  # Verifica el contenido de cada archivo contra lo subido (cryptcheck compara
  # los hashes de los datos cifrados), no solo el tamaño.
  if ! correr cryptcheck "$DIR" cifrado: --include "*.dump" --one-way; then
    echo "[drive] ERROR: hay backups locales que no están bien en Drive." >&2
    informar "ERROR: hay backups que no están bien en Drive"
    return 1
  fi
  # Retención en Drive: solo si hay un backup local reciente (si backup.sh
  # viene fallando, no se vacía Drive) y nunca por debajo de un mínimo de archivos.
  reciente="$(find "$DIR" -name "*.dump" -type f -mmin -2880 | head -n 1)"
  en_drive="$(rclone lsf cifrado: --include "*.dump" --files-only 2>/dev/null | wc -l)"
  if [ -n "$reciente" ] && [ "$en_drive" -gt "$MINIMO_EN_DRIVE" ]; then
    correr delete cifrado: --include "*.dump" --min-age "${RETENCION}d" -v || \
      echo "[drive] ERROR: no se pudo aplicar la retención en Drive." >&2
  else
    echo "[drive] retención en Drive salteada (sin backup local de < 48 h o con $en_drive archivos)."
  fi
  # Archivos subidos (fotos y material), si hay.
  if [ -d "$MEDIA" ] && [ -n "$(find "$MEDIA" -type f | head -n 1)" ]; then
    if ! correr copy "$MEDIA" cifrado:archivos --ignore-existing --stats-one-line -v; then
      echo "[drive] ERROR: falló la copia de los archivos subidos." >&2
      informar "ERROR: falló la copia de los archivos subidos"
      return 1
    fi
    if ! correr cryptcheck "$MEDIA" cifrado:archivos --one-way; then
      echo "[drive] ERROR: hay archivos subidos que no están bien en Drive." >&2
      informar "ERROR: hay archivos subidos que no están bien en Drive"
      return 1
    fi
  fi
  echo "[drive] OK: backups copiados y verificados ($(date -u +%Y-%m-%dT%H:%MZ))."
  informar "OK"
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
