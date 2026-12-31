# Archivos subidos (fotos de la página y material)

Las fotos de la página principal y el material de los módulos se pueden subir desde el panel en vez de pegar links de Drive.

## Dónde quedan
- En el servidor, en el volumen de Docker `media`, montado en `/app/media` en `backend` y `worker`.
- La ruta es `tipo/año/mes/<uuid>.<ext>`. Nunca se usa el nombre que mandó el usuario; ese nombre solo se guarda en la base para mostrarlo.
- Nunca se sirven directo desde disco. No hay `MEDIA_URL` ni `location` de nginx: siempre pasan por una vista que decide quién los ve.
  - **Fotos:** `GET /api/v1/publico/fotos/<id>/`. Son públicas, porque son las de la página.
  - **Material:** `GET /api/v1/campus/materiales/<id>/archivo/`. Solo lo ve una inscripta confirmada de esa cohorte, y solo cuando su módulo ya está habilitado; para cualquier otra persona da 404.
  - **Entregas de las alumnas:** `GET /api/v1/actividades/archivos/<id>/` (solo quien lo subió) y `GET /api/v1/escuela/entregas/archivos/<id>/` (panel, y solo si se entregó).
  - **Panel:** `GET /api/v1/escuela/campus/materiales/<id>/archivo/`.
- El volumen tiene que ser del usuario `app` (uid 1000) de la imagen del backend. `backup-drive` lo monta con `nocopy` para no llenarlo con el `/media` de la imagen de rclone si arranca primero.
- Si subir un archivo da `Permission denied: '/app/media/...'` (volumen creado antes de ese arreglo), se corrige una vez con:
  `docker compose exec -u root backend sh -c 'rmdir /app/media/cdrom /app/media/floppy /app/media/usb 2>/dev/null; chown app:app /app/media'`

## Qué se acepta
| | Formatos | Máximo | Qué se hace |
|---|---|---|---|
| Foto | JPG, PNG, WEBP | 15 MB | Se achica a 2400 px de lado y se vuelve a codificar (JPG, o PNG si tiene transparencia). Se descartan los metadatos, por ejemplo la ubicación GPS. |
| Entrega | PDF, JPG, PNG | 15 MB | Igual que el material, a 2400 px. Hasta 10 por actividad y 500 MB por alumna. |
| Material | PDF, JPG, PNG | 30 MB | El PDF se guarda tal cual, con la firma del archivo verificada. Las imágenes reciben el mismo tratamiento que las fotos. |

Las grabaciones de las clases siguen por link: son demasiado pesadas.

## Límite de subida en el servidor
El nginx del contenedor `frontend` acepta hasta 35 MB (`client_max_body_size 35m`). **El nginx nativo del servidor, el de TLS, también tiene su propio límite.** Su valor por defecto es 1 MB y rechaza la subida antes de que llegue a la plataforma. En su `server` hay que poner:

```nginx
client_max_body_size 35m;
```

## Limpieza
Una tarea diaria (4:30, `archivos.tasks.limpiar_archivos_huerfanos`) borra los archivos que ya no usa nada:
- una foto que no está en ninguna página;
- un material que se borró o se reemplazó;
- lo que una alumna subió y no llegó a entregar, o reemplazó.

Solo borra archivos de más de un día, para cubrir lo que se subió y todavía no se guardó en el formulario.

## Backup
El servicio `backup-drive` también copia el volumen `media` a Drive, cifrado, en la carpeta `archivos` del mismo remoto que los backups de la base. Ver `docs/backups.md`.
- No tiene retención: cada archivo tiene un nombre único y no cambia, así que solo se suben los nuevos.
- Después de copiar, se verifica cada archivo (`cryptcheck`).

### Restaurar los archivos
Con el mismo `.env.backup-drive` del servidor:

```bash
docker run --rm --user 1000:1000 --env-file .env.backup-drive \
  -e HOME=/tmp -e RCLONE_CONFIG=/tmp/rclone.conf --tmpfs /tmp:uid=1000,gid=1000 \
  -v sapikuna-formacion_media:/media rclone/rclone:1.76.0 copy cifrado:archivos /media
```

El nombre del volumen depende de la carpeta del proyecto: buscalo con `docker volume ls`. El uid 1000 es el usuario `app` del backend, que tiene que poder leer y escribir esos archivos.
