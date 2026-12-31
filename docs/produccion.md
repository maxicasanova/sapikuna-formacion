# Producción

**Regla: el servidor corre siempre una versión de `main`, marcada con un tag**, sea o no la versión estable.
Nunca `dev`, nunca una rama de tarea, nunca cambios hechos a mano en el servidor.
Así lo que está publicado se puede saber (`git describe --tags` en el servidor),
repetir y volver atrás.

## Cómo llega algo a producción

1. Todo se integra primero en `dev` por PR (ver CLAUDE.md, "Flujo de trabajo").
2. **El humano decide el deploy**: abre (o pide abrir) un PR de `dev` a `main` y lo mergea él.
   Claude nunca mergea a `main`.
3. Se marca la versión en `main` con un tag:
   - **`v0.x.y` mientras no hay versión estable** (antes de abrir la inscripción real):
     `main` es "lo que está publicado", no "lo que está terminado".
   - **`v1.0.0` cuando el humano la declare estable**; de ahí en más `v1.1.0` para cosas
     nuevas y `v1.0.1` para arreglos.
   ```bash
   git checkout main && git pull
   git tag -a v0.1.0 -m "Qué incluye, en una línea"
   git push origin v0.1.0
   ```
4. En el servidor, desde la carpeta del repo:
   ```bash
   infra/deploy.sh v0.1.0
   ```
   El script se niega si el tag no está en `main` o si hay cambios sin commitear en el servidor.
   Hace un backup de la base, deja el repo en ese tag y reconstruye los contenedores.
5. Revisar `docker compose logs --tail=50 backend`: las migraciones quedaron aplicadas y el servidor arrancó.

## Arreglos urgentes

Igual que lo demás, pero corto: rama `fix/...` desde `dev`, PR a `dev`, PR de `dev` a `main` y tag.
Nunca un cambio a mano en el servidor: el próximo deploy lo borraría y nadie sabría que existió.

## Volver atrás

Sin migraciones nuevas en la versión que se saca: `infra/deploy.sh <tag anterior>`.

Si la versión que se saca tenía una migración nueva, el código viejo puede no andar con la
base nueva. En ese orden (no usar el paso 4 de "Restaurar de verdad" de `docs/backups.md`:
levantaría el código nuevo y volvería a aplicar las migraciones):
1. `docker compose stop backend worker beat`.
2. Restaurar el backup que hizo el deploy (paso 3 de "Restaurar de verdad" en `docs/backups.md`).
3. `infra/deploy.sh <tag anterior>`.

O arreglar hacia adelante con una versión nueva.

## Qué no va en el repo

`.env`, `.env.backup-drive` y la configuración del nginx del servidor (TLS) viven solo en el servidor.
