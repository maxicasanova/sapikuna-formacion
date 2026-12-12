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

Si cambian las dependencias o la imagen del frontend, recrear su volumen anónimo de `node_modules`: `docker compose up --build -V frontend`. Si no, Compose conserva el `node_modules` viejo aunque la imagen sea nueva.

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

## Mercado Pago

Cada escuela carga sus credenciales en Django Admin (**Pagos → Configuración de Mercado Pago**): public key, access token y secreto de webhook. En el panel de Mercado Pago, la URL de notificaciones es `https://<dominio>/api/v1/pagos/webhook/mercadopago/<slug-de-la-escuela>/` (evento *Pagos*). `BACKEND_PUBLIC_URL` en `.env` tiene que ser ese dominio.

- La inscripción se confirma **solo** por webhook con firma válida; la vuelta del navegador no confirma nada.
- Si Mercado Pago aprueba un monto o moneda distinto, el pago no se confirma y se avisa por email a la escuela.
- Un pago que llega con la reserva vencida y sin lugar confirma igual la inscripción (la plata ya entró) y avisa a la escuela.
- Las reservas vencidas se liberan cada 5 minutos (servicio `beat`).

## Emails

Salen por Celery (`core.tasks.enviar_email`, con reintentos) y recién cuando la transacción confirma. En dev se imprimen en la consola del `worker`; en producción se configura SMTP con las variables `EMAIL_*` y `DEFAULT_FROM_EMAIL` del `.env`. Las plantillas (texto plano) están en `backend/inscripciones/templates/emails/` y se pueden ajustar sin tocar código.


## Avisos de errores

Con `ALERTAS_EMAILS` en `.env` (una o más direcciones separadas por coma), producción manda un email cuando:
- el servidor responde con un error 500;
- falla una tarea de Celery (emails, vencimientos, backups);
- la aplicación registra un error (por ejemplo, el webhook de Mercado Pago no puede consultar un pago, o un pago llega con un monto distinto);
- la revisión diaria encuentra un problema con los backups o con la copia a Drive.

El mismo error se avisa como mucho una vez cada 15 minutos. Los avisos usan el mismo SMTP que el resto de los emails. Solo actúan con `DEBUG=False`.
