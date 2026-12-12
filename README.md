# Sapikuna Formación

Plataforma de formación online de Sapikuna — Taller & Estudio Textil: inscripción y cobro de formaciones por cohorte, clases híbridas, grabaciones, asistencia y entregas.

Convenciones y reglas del proyecto: [`CLAUDE.md`](CLAUDE.md). Specs por entrega: [`docs/specs/`](docs/specs/).

## Levantar el entorno

```bash
cp .env.example .env
cp docker-compose.override.yml.example docker-compose.override.yml   # solo en desarrollo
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

## Producción

En el servidor **no** se copia `docker-compose.override.yml`: el backend corre con gunicorn desde la imagen (sin montar el código) y el frontend se sirve con nginx en `127.0.0.1:8080`. El nginx del servidor termina TLS y le pasa el tráfico a ese puerto con estos headers (el límite de intentos de login depende de `X-Forwarded-For`):

```nginx
proxy_set_header Host $host;
proxy_set_header X-Forwarded-For $remote_addr;
proxy_set_header X-Forwarded-Proto $scheme;
```
