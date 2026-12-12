#!/bin/sh
# Restaura un backup de pg_dump sobre una base. Uso (desde el servidor):
#
#   docker compose run --rm -e DESTINO=plataforma_db backup \
#     sh /usr/local/bin/restaurar.sh /var/lib/postgresql/dumps/<archivo>.dump
#
# DESTINO es la base donde se restaura. Restaurar sobre la base real borra lo
# que tenga: para probar un backup, usar una base nueva (ver docs/backups.md).
set -eu

ARCHIVO="${1:?Indicá el archivo .dump a restaurar}"
DESTINO="${DESTINO:?Indicá la base de destino en DESTINO}"

pg_restore --list "$ARCHIVO" > /dev/null
pg_restore --clean --if-exists --no-owner --dbname="$DESTINO" "$ARCHIVO"
echo "[restaurar] $ARCHIVO restaurado en $DESTINO"
