# Backups de la base

## Qué hay

- Servicio `backup` en `docker-compose.yml`: corre `infra/backup/backup.sh` con la misma imagen que la base (`postgres:16-alpine`) y sin root.
- Un backup al arrancar y después cada 24 horas, con `pg_dump` en formato custom (comprimido).
- **Cada backup se verifica** (`pg_restore --list`) antes de darlo por bueno. Si falla, se conservan los anteriores y el log dice `[backup] ERROR`.
- Retención: `BACKUP_DIAS_RETENCION` (14 días por defecto, en `.env`). Los viejos se borran solo después de un backup nuevo verificado.
- Se guardan en el volumen `backups` (carpeta `dumps/`), en el mismo servidor.
- El CI hace backup y restauración de punta a punta en cada PR.

## ⚠️ Pendiente: copia fuera del servidor

Hoy los backups viven en el mismo servidor que la base: protegen contra errores (un borrado, una migración que sale mal), **no contra perder el servidor**. Falta decidir una copia externa. Opciones:

1. **Backups automáticos del proveedor del servidor** (snapshot semanal del droplet/VPS, se activa en el panel; no toca el código). Lo más simple.
2. **Copia diaria a un almacenamiento externo** (Google Drive, S3 o Spaces) con rclone. Es más completo, pero suma una dependencia (requiere auditoría y OK) y credenciales.

## Comandos

```bash
# Ver los logs del último backup
docker compose logs --tail=20 backup

# Listar los backups
docker compose exec backup ls -lh /var/lib/postgresql/dumps

# Hacer un backup ahora (además del diario)
docker compose exec -e BACKUP_UNA_VEZ=1 backup sh /usr/local/bin/backup.sh

# Bajar un backup a tu máquina
docker compose cp backup:/var/lib/postgresql/dumps/<archivo>.dump ./
```

## Probar que un backup sirve (recomendado una vez por mes)

Restaurar en una base **nueva** (el script se niega a tocar una base que ya tiene tablas):

```bash
docker compose exec db sh -c 'createdb -U "$POSTGRES_USER" prueba_restauracion'
docker compose run --rm -e DESTINO=prueba_restauracion backup \
  sh /usr/local/bin/restaurar.sh /var/lib/postgresql/dumps/<archivo>.dump
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d prueba_restauracion -c "select count(*) from inscripciones_inscripcion"'
docker compose exec db sh -c 'dropdb -U "$POSTGRES_USER" prueba_restauracion'
```

## Restaurar de verdad (emergencia)

1. Frenar lo que escribe en la base: `docker compose stop backend worker beat`.
2. Hacer un backup del estado actual por las dudas: `docker compose exec -e BACKUP_UNA_VEZ=1 backup sh /usr/local/bin/backup.sh`.
3. Restaurar reemplazando todo (borra el schema entero y restaura en una sola transacción; si algo falla, corta):
   `docker compose run --rm -e DESTINO=<POSTGRES_DB de tu .env> -e REEMPLAZAR=1 backup sh /usr/local/bin/restaurar.sh /var/lib/postgresql/dumps/<archivo>.dump`
4. Levantar todo: `docker compose up -d` (el backend aplica solo las migraciones que falten).

Los pagos de Mercado Pago que entraron después del backup restaurado no se pierden: están en Mercado Pago y se pueden reconciliar con el número de operación.

## Detalles

- Si el servidor o el contenedor se reinician, no se repite el backup si ya hay uno de las últimas 20 horas.
- Si un backup falla (por ejemplo, la base caída), reintenta a la hora.
- La imagen de Postgres declara un volumen interno (`/var/lib/postgresql/data`) que el servicio `backup` no usa; cada contenedor nuevo deja uno vacío. Se limpian con `docker volume prune`.
