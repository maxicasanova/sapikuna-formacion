# Producción

**Regla: el servidor corre siempre una versión de `main`, marcada con un tag**, sea o no la versión estable.
Nunca `dev`, nunca una rama de tarea, nunca cambios hechos a mano en el servidor.
Así lo que está publicado se puede saber (`git describe --tags` en el servidor),
repetir y volver atrás.

## Cómo llega algo a producción

1. Todo se integra primero en `dev` por PR (ver CLAUDE.md, "Flujo de trabajo").
2. **El humano decide el deploy.** El PR de `dev` a `main` lo mergea él, o Claude si el humano
   se lo pide en el momento y para ese pase (un OK anterior no vale para el siguiente), con el
   CI en verde y dejando constancia en el PR.
3. Se marca la versión en `main` con un tag:
   - **`v0.x.y` mientras no hay versión estable** (antes de abrir la inscripción real):
     `main` es "lo que está publicado", no "lo que está terminado".
   - **`v1.0.0` cuando el humano la declare estable**; de ahí en más `v1.1.0` para cosas
     nuevas y `v1.0.1` para arreglos.
   ```bash
   git checkout main && git pull && git fetch --tags
   git tag -a v0.x.y -m "Qué incluye, en una línea"
   git push origin v0.x.y
   ```
   **Un tag nunca se mueve ni se reusa**: si salió mal, se saca el siguiente. El servidor rechaza
   un tag que ya tenía y cambió de commit.
4. Llevar la versión al servidor. **El servidor no tiene acceso a GitHub**: su `origin` es el
   archivo `sapikuna.bundle` en el home del usuario que despliega, que se reemplaza en cada deploy
   (no borrarlo: también hace falta para volver atrás). Desde la computadora, con
   `main` al día y el tag ya creado (paso 3):
   ```bash
   git bundle create sapikuna.bundle main --tags
   git bundle verify sapikuna.bundle
   scp sapikuna.bundle <usuario>@<servidor>:
   ```
   Si se saltea este paso, `deploy.sh` responde "no existe el tag".
5. En el servidor, desde la carpeta del repo, sin hacer `git checkout` a mano (lo hace el script,
   y así registra bien desde qué versión se pasó):
   ```bash
   infra/deploy.sh v0.x.y
   ```
   El script se niega si el tag no está en `main` o si hay cambios sin commitear en el servidor.
   Hace un backup de la base, deja el repo en ese tag y reconstruye los contenedores.
6. Revisar `docker compose logs --tail=50 backend`: las migraciones quedaron aplicadas y el servidor arrancó.

## Arreglos urgentes

Igual que lo demás, pero corto: rama `fix/...` desde `dev`, PR a `dev`, PR de `dev` a `main` y tag.
Nunca un cambio a mano en el servidor: el próximo deploy lo borraría y nadie sabría que existió.

## Volver atrás

La primera versión con tag es `v0.2.0` (01/01/2027): no se puede volver más atrás con el script.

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
