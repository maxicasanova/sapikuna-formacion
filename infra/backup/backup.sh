#!/bin/sh
# Backup diario de la base con pg_dump (formato custom, comprimido).
# Corre en el servicio `backup` de docker-compose.yml, con la misma imagen
# postgres:16-alpine que la base (pg_dump de la misma versión que el servidor)
# y sin root (usuario postgres, uid 70).
#
# Cada backup se verifica con `pg_restore --list` antes de darlo por bueno:
# un archivo que no se puede leer no reemplaza a nada ni cuenta como backup.
#
# Variables: PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE (las de libpq),
# BACKUP_DIR (default /var/lib/postgresql/dumps), BACKUP_DIAS_RETENCION
# (default 14), BACKUP_INTERVALO_SEGUNDOS (default 86400) y BACKUP_UNA_VEZ=1
# para correr una sola vez y salir (lo usa el CI y sirve para un backup a mano).
set -eu

DIR="${BACKUP_DIR:-/var/lib/postgresql/dumps}"
RETENCION="${BACKUP_DIAS_RETENCION:-14}"
INTERVALO="${BACKUP_INTERVALO_SEGUNDOS:-86400}"
mkdir -p "$DIR"

hacer_backup() {
  marca="$(date -u +%Y%m%d-%H%M%S)"
  destino="$DIR/${PGDATABASE}-${marca}.dump"
  if pg_dump --format=custom --no-owner --file="$destino.tmp" \
      && pg_restore --list "$destino.tmp" > /dev/null; then
    mv "$destino.tmp" "$destino"
    echo "[backup] OK $(basename "$destino") ($(du -h "$destino" | cut -f1))"
  else
    rm -f "$destino.tmp"
    echo "[backup] ERROR: el backup de $marca falló; se conservan los anteriores." >&2
    return 1
  fi
  # Retención: solo se borran backups viejos después de uno nuevo verificado.
  find "$DIR" -name "${PGDATABASE}-*.dump" -type f -mtime +"$RETENCION" -print -delete \
    | sed 's/^/[backup] borrado por retención: /'
}

if [ "${BACKUP_UNA_VEZ:-0}" = "1" ]; then
  hacer_backup
  exit $?
fi

while true; do
  hacer_backup || true
  sleep "$INTERVALO"
done
