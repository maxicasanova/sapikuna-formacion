# Sapikuna Formación

Plataforma de formación online de Sapikuna — Taller & Estudio Textil: inscripción y cobro de formaciones por cohorte, clases híbridas, grabaciones, asistencia y entregas.

Convenciones y reglas del proyecto: [`CLAUDE.md`](CLAUDE.md). Specs por entrega: [`docs/specs/`](docs/specs/).

## Levantar el entorno

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: http://localhost:5173
- API: http://localhost:8000/api/v1/health/
- Admin de Django: http://localhost:8000/admin/ (crear el usuario con `docker compose exec backend python manage.py createsuperuser`)

## Tests

```bash
docker compose exec backend pytest
docker compose exec frontend npm run test
```
