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
# (default 14), BACKUP_INTERVALO_SEGUNDOS (default 86400),
# BACKUP_REINTENTO_SEGUNDOS (default 3600) y BACKUP_UNA_VEZ=1 para correr una
# sola vez y salir (lo usa el CI y sirve para un backup a mano).
set -u

DIR="${BACKUP_DIR:-/var/lib/postgresql/dumps}"
RETENCION="${BACKUP_DIAS_RETENCION:-14}"
INTERVALO="${BACKUP_INTERVALO_SEGUNDOS:-86400}"
REINTENTO="${BACKUP_REINTENTO_SEGUNDOS:-3600}"
mkdir -p "$DIR" || exit 1

# Sin `set -e` a propósito: cada paso se chequea explícitamente (dentro de un
# `if` o `||`, set -e no aplica y un error podría pasar como "OK").
hacer_backup() {
  marca="$(date -u +%Y%m%d-%H%M%S)"
  destino="$DIR/${PGDATABASE}-${marca}.dump"
  if ! pg_dump --format=custom --no-owner --file="$destino.tmp"; then
    rm -f "$destino.tmp"
    echo "[backup] ERROR: pg_dump falló ($marca); se conservan los anteriores." >&2
    return 1
  fi
  if ! pg_restore --list "$destino.tmp" > /dev/null; then
    rm -f "$destino.tmp"
    echo "[backup] ERROR: el archivo de $marca no se puede leer; se conservan los anteriores." >&2
    return 1
  fi
  if ! mv "$destino.tmp" "$destino"; then
    echo "[backup] ERROR: no se pudo guardar $destino." >&2
    return 1
  fi
  echo "[backup] OK $(basename "$destino") ($(du -h "$destino" | cut -f1))"

  # Retención: solo después de un backup nuevo verificado. -mtime +(N-1)
  # borra los que tienen N días o más (find cuenta días completos).
  find "$DIR" -name "${PGDATABASE}-*.dump" -type f -mtime +"$((RETENCION - 1))" -print -delete \
    | sed 's/^/[backup] borrado por retención: /'
  # Temporales que quedaron de un contenedor cortado a la mitad.
  find "$DIR" -name "*.dump.tmp" -type f -mtime +0 -delete
  return 0
}

if [ "${BACKUP_UNA_VEZ:-0}" = "1" ]; then
  hacer_backup
  exit $?
fi

# Al arrancar (reinicio del servidor o del contenedor) no repetir si ya hay un
# backup de las últimas 20 horas: espera a que le toque.
reciente="$(find "$DIR" -name "${PGDATABASE}-*.dump" -type f -mmin -1200 | head -n 1)"
if [ -n "$reciente" ]; then
  # Espera solo lo que falta para cumplir el intervalo desde ese backup.
  edad=$(( $(date +%s) - $(date -r "$reciente" +%s) ))
  espera=$(( INTERVALO - edad ))
  [ "$espera" -lt 0 ] && espera=0
  echo "[backup] ya hay un backup reciente ($(basename "$reciente")); el próximo en $espera s."
  sleep "$espera"
fi

while true; do
  if hacer_backup; then
    sleep "$INTERVALO"
  else
    echo "[backup] reintento en $REINTENTO s." >&2
    sleep "$REINTENTO"
  fi
done
