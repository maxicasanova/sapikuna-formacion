# Plataforma educativa — CLAUDE.md

Plataforma para escuelas online con formaciones por cohorte, clases híbridas (presenciales + sincrónicas + asincrónicas) y cobro en cuotas. Primera escuela: **Sapikuna — Taller & Estudio Textil** (Tucumán). Diseñada para sumar otras escuelas más adelante: todo cuelga de `Escuela` aunque hoy haya una sola.

Visión, alcance y roadmap: doc "Plataforma educativa: el Norte". Specs de cada entrega: `docs/specs/`.

## Stack
- **Backend**: Python 3.12 + Django 5 + DRF + Celery + Redis
- **Frontend**: React 18 + Vite + Tailwind CSS
- **DB**: PostgreSQL 16
- **Infra**: Docker + Docker Compose (monorepo), nginx nativo con TLS en el servidor

## Estructura
```
backend/
  config/          # settings (base/dev/stage/prod), urls, wsgi, celery
  core/            # permisos base, paginación, http, checks, utilidades
  usuarios/        # Usuario custom (email como login), auth por sesión
  escuelas/        # Escuela
  cursos/          # Curso, Edicion, PlanPago
  inscripciones/   # Inscripcion
  pagos/           # Pago, ConfiguracionMercadoPago, cliente y webhook de Mercado Pago
frontend/
  src/api/         # servicios de API (nunca fetch directo desde componentes)
  src/components/
  src/hooks/
  src/pages/
docs/specs/
```

## Comandos
```bash
docker compose up --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py seed_sapikuna
docker compose exec backend pytest
docker compose exec frontend npm run test
docker compose exec backend python manage.py makemigrations --check --dry-run
```

## Checklist antes de reportar una tarea de backend como lista
1. `docker compose build backend` (y `frontend` si se tocó) sin errores.
2. `makemigrations --check --dry-run` sin cambios pendientes.
3. Suite completa en verde (`pytest` y `npm run test`). Necesario pero no suficiente: pytest migra su propia base efímera.
4. `docker compose up -d --build backend worker` y confirmar en los logs que las migraciones quedaron aplicadas sobre la base real.
5. Si hay migración nueva: correrla una vez contra una base vacía.

## Convenciones
### Backend
- snake_case; lógica de negocio en `services.py`, nunca en views ni models.
- Permisos custom en `permissions.py` de cada app; helper `core.permissions.permiso_requerido(codename, mensaje)`.
- `select_related` / `prefetch_related` para evitar N+1. Modelos siempre con `__str__`.
- Tests: `test_should_<resultado>_when_<condición>`.
- Errores de API: `{"code": "...", "detail": "..."}`; conflictos de negocio → 409.
### Frontend
- Componentes funcionales, uno por archivo; camelCase / PascalCase.
- Llamadas a la API solo vía `src/api/`; siempre manejar loading, error y data.
- Escala de z-index: `z-10` overlay local, `z-20` chrome de página, `z-40` botón flotante, `z-50` modal, `z-[60]` modal apilado, `z-[70]` visor de archivos.
- Ancho de página con una constante compartida (`PAGE_CONTAINER`), nunca repetir el literal.

## Reglas duras (seguridad y dinero)
- **Montos siempre calculados en el backend.** El frontend manda ids, nunca precios.
- **Mercado Pago:** se confirma solo por webhook, con firma validada e idempotencia. La vuelta del navegador nunca confirma un pago.
- **Credenciales** (Mercado Pago, Google, SMTP) por variables de entorno o Django Admin; nunca en el código ni expuestas por la API. Nunca commitear `.env`.
- **Sesión por cookie `HttpOnly`** + CSRF. Nunca guardar tokens en `localStorage`.
- **Contenedores sin root.**
- **Docs de la API** (`/api/schema/`, `/api/docs/`) no se registran en producción (`EXPONER_DOCS_API=False`).
- **Permisos granulares con doble resguardo:** 403 en la API (el resguardo real) y la opción ausente en la UI (nunca deshabilitada o gris). Cada permiso se expone en `/auth/me/` como `puede_*`.
- **Condiciones de carrera en cupos:** cualquier operación que ocupe un lugar va dentro de `transaction.atomic()` con `select_for_update()` sobre la edición, y tiene un test con threads.

## NO tocar sin preguntar
- Migraciones ya aplicadas en producción (solo crear nuevas).
- `config/settings/prod.py`.
- El modelo `Usuario`.
- **Agregar dependencias:** siempre correr antes el skill `/dependency-security-check` (`.claude/skills/dependency-security-check/`) y preguntar.

## Flujo de trabajo
- Rama base `dev`; una rama por tarea (`feature/...`, `fix/...`, `docs/...`) desde `dev`. Nunca pushear directo a `dev` ni a `main`.
- Cada rama se integra por PR hacia `dev`.

### Quién mergea a `dev`
Claude puede mergear un PR a `dev` **solo si se cumplen las tres condiciones**, y deja constancia en un comentario del PR:
1. **CI en verde** (tests de backend y frontend, `makemigrations --check`, migraciones sobre base vacía, build del frontend).
2. **Control contra este archivo**: montos calculados en el backend; Mercado Pago confirmado solo por webhook con firma e idempotencia; sin secretos en el código; permisos con doble resguardo; sesión por cookie + CSRF; tests que cubren los criterios de aceptación de la spec.
3. **Revisión independiente** de un agente que no escribió el código. Todo hallazgo real se corrige (y vuelve a pasar el CI) antes de mergear.

### Siempre frena y se le pregunta al humano
- Agregar dependencias (correr antes `/dependency-security-check`).
- Decisiones de negocio que la spec no cubre.
- Migraciones que borren o transformen datos.
- Cambios en `config/settings/prod.py` o en la configuración de producción.
- Cualquier cosa con credenciales reales.
- **Todo merge a `main`**: es deploy y lo decide siempre el humano. Claude lo mergea solo si el humano se lo pide en el momento y para ese pase, con el CI en verde y constancia en el PR. `main` + tags para lo que va a producción.

## Producción
- **El servidor corre siempre un tag de `main`**, sea o no la versión estable: nunca `dev`, una rama de tarea ni cambios a mano en el servidor. Si se despliega algo, primero pasa a `main` (lo decide el humano) y se taguea.
- Tags `v0.x.y` hasta que el humano declare la versión estable (`v1.0.0`).
- Deploy solo con `infra/deploy.sh <tag>`: se niega si el tag no está en `main` o si hay cambios sin commitear, y hace backup antes. El servidor no tiene acceso a GitHub: antes se le sube un `.bundle` con `main` y los tags. Detalle en `docs/produccion.md`.
- Si Claude detecta que el servidor corre algo que no es un tag de `main`, lo avisa como hallazgo bloqueante.
