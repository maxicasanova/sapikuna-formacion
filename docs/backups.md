# Backups de la base

## Qué hay

- Servicio `backup` en `docker-compose.yml`: corre `infra/backup/backup.sh` con la misma imagen que la base (`postgres:16-alpine`) y sin root.
- Un backup al arrancar y después cada 24 horas, con `pg_dump` en formato custom (comprimido).
- **Cada backup se verifica** (`pg_restore --list`) antes de darlo por bueno. Si falla, se conservan los anteriores y el log dice `[backup] ERROR`.
- Retención: `BACKUP_DIAS_RETENCION` (14 días por defecto, en `.env`). Los viejos se borran solo después de un backup nuevo verificado.
- Se guardan en el volumen `backups` (carpeta `dumps/`) y se copian cifrados a Google Drive (ver abajo).
- El CI hace backup y restauración de punta a punta en cada PR.

## Copia cifrada a Google Drive (servicio `backup-drive`)

Cada 6 horas copia a Google Drive los backups nuevos, **cifrados con rclone crypt**: en Drive no se pueden leer ni los nombres ni el contenido sin la contraseña. Verifica el contenido de cada archivo subido (`rclone cryptcheck`) y guarda 90 días allá (`DRIVE_DIAS_RETENCION`); la retención nunca deja menos de 7 archivos ni corre si no hay un backup local reciente. Si rclone falla, el log dice `[drive] ERROR`, nunca OK. Usa la imagen oficial `rclone/rclone:1.76.0`, sin root y con los backups en solo lectura. Las credenciales están solo en `.env.backup-drive`: backend y worker no las ven. Mientras ese archivo no exista, el servicio no copia nada y lo dice en el log.

También copia, cifrados, los archivos subidos desde el panel (fotos y material, volumen `media`) a la carpeta `archivos` del mismo remoto, sin retención. Ver `docs/archivos.md`, que también explica cómo restaurarlos.

### Configurarla (una sola vez, la hace una persona)

1. **Cliente OAuth propio en Google Cloud** (en la cuenta de Google donde se guardan los backups):
   - Crear un proyecto → *APIs & Services* → habilitar **Google Drive API**.
   - *OAuth consent screen*: tipo External y **Publishing status: "In production"**. Si queda en "Testing", el permiso vence a los 7 días y la copia se corta (pasó en TuClub).
   - *Credentials* → *Create OAuth client ID* → tipo **Desktop app**. **Guardar el Client ID y el Client secret en un gestor de contraseñas**: Google muestra el secret una sola vez y hacen falta para recuperar los backups si se pierde el servidor.
2. **Autorizar desde tu computadora** (con [rclone instalado](https://rclone.org/install/), versión 1.76 o más nueva), con el asistente:
   ```bash
   rclone config
   ```
   `n` (new remote) → nombre `drive` → tipo **Google Drive** → pegar el Client ID y el Client secret → scope **`drive.file`** ("access to files created by rclone only") → dejar el resto por defecto → *Use auto config?* `y` → en el navegador, iniciar sesión con la cuenta de los backups y permitir → *Shared Drive?* `n` → confirmar.
   Después, `rclone config show drive` muestra la línea `token = {...}`: copiar ese JSON entero, en una sola línea. Con `drive.file`, rclone solo ve las carpetas que crea él: no puede leer el resto del Drive.
3. **Elegir dos contraseñas de cifrado** (largas, distintas, generadas por un gestor de contraseñas) y **guardarlas en el gestor**. Sin ellas los backups de Drive no se pueden abrir nunca más. Pasarlas por `rclone obscure`:
   ```bash
   rclone obscure "<contraseña 1>"
   rclone obscure "<contraseña 2>"
   ```
4. En el servidor (Docker Compose 2.24 o más nuevo): `cp .env.backup-drive.example .env.backup-drive`, completar los valores (Client ID y secret, token del paso 2, las dos contraseñas "obscured" del paso 3) y levantar el servicio: `docker compose up -d backup-drive`.
5. Confirmar en el log que copió: `docker compose logs --tail=20 backup-drive` tiene que decir `[drive] OK`. Revisarlo cada tanto: si dice `[drive] ERROR`, casi siempre es el permiso de Google vencido o revocado (repetir el paso 2 y actualizar el token).

### Recuperar un backup desde Drive (si se perdió el servidor)

En cualquier computadora con rclone, con el Client ID, el Client secret y las dos contraseñas guardados en el gestor (el token del servidor perdido no hace falta):

1. `rclone config` y crear el remoto `drive` igual que en el paso 2 de arriba, con **el mismo Client ID** y la misma cuenta de Google (con `drive.file`, otro Client ID no ve la carpeta).
2. Crear el remoto cifrado con las contraseñas originales (no las "obscured"); `--obscure` hace que rclone las cifre siempre, sin adivinar:
   ```bash
   rclone config create cifrado crypt remote=drive:sapikuna-backups password='<contraseña 1>' password2='<contraseña 2>' --obscure
   rclone ls cifrado:                        # lista los backups descifrados
   rclone copy cifrado:<archivo>.dump ./     # baja uno descifrado
   ```
3. Restaurarlo en el servidor nuevo con `restaurar.sh` (ver abajo).

## Avisos automáticos

Todos los días a las 11 (hora de Argentina) el worker revisa los backups y manda un email a `ALERTAS_EMAILS` (en `.env`) si el último backup tiene más de 26 horas, si la última copia a Drive falló o tiene más de 13 horas, o si la copia a Drive no está configurada. El worker ve los backups en solo lectura; `backup-drive` deja su estado en `estado/drive.txt` del mismo volumen.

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
