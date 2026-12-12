#!/bin/sh
# Restaura un backup de pg_dump. Uso (ver docs/backups.md):
#
#   # Probar un backup en una base nueva y vacía:
#   docker compose run --rm -e DESTINO=prueba_restauracion backup \
#     sh /usr/local/bin/restaurar.sh /var/lib/postgresql/dumps/<archivo>.dump
#
#   # Emergencia, sobre la base real (borra TODO lo que tenga):
#   docker compose run --rm -e DESTINO=plataforma_db -e REEMPLAZAR=1 backup \
#     sh /usr/local/bin/restaurar.sh /var/lib/postgresql/dumps/<archivo>.dump
#
# Sin REEMPLAZAR=1 se niega a tocar una base que ya tiene tablas. Con
# REEMPLAZAR=1 borra el schema public entero (no solo lo que está en el
# backup: así no quedan tablas de migraciones posteriores mezcladas) y
# restaura en una sola transacción, cortando ante el primer error.
set -eu

ARCHIVO="${1:?Indicá el archivo .dump a restaurar}"
DESTINO="${DESTINO:?Indicá la base de destino en DESTINO}"

pg_restore --list "$ARCHIVO" > /dev/null

tablas="$(psql -d "$DESTINO" -tAc "select count(*) from information_schema.tables where table_schema = 'public'")"
if [ "$tablas" != "0" ]; then
  if [ "${REEMPLAZAR:-0}" != "1" ]; then
    echo "[restaurar] $DESTINO ya tiene $tablas tablas. Para reemplazarla agregá -e REEMPLAZAR=1 (borra todo)." >&2
    exit 1
  fi
  echo "[restaurar] borrando el contenido de $DESTINO…"
  psql -d "$DESTINO" -v ON_ERROR_STOP=1 -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
fi

pg_restore --no-owner --single-transaction --exit-on-error --dbname="$DESTINO" "$ARCHIVO"
echo "[restaurar] $ARCHIVO restaurado en $DESTINO"
