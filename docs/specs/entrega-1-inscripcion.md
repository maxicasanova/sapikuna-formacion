# Spec — Entrega 1: inscripción y pago de la Diplomatura

> **Nombre (31/12/2026):** Marisa eligió no usar "diplomatura". El curso se llama **Formación Integral en Telar**, el menú dice "Formación" y la cohorte es `formacion-2027`. Donde esta spec dice "diplomatura", vale "formación".

**Objetivo:** que una persona pueda entrar a la página de la diplomatura, crear su cuenta, completar sus datos, elegir un plan de pago y pagar con Mercado Pago, y que la escuela vea las inscriptas en un panel. Todo antes de abrir la difusión de la cohorte de abril de 2027.

**Referencia visual:** canvas "Sapikuna: inscripción a la diplomatura" (4 pantallas: página de la diplomatura, inscripción, confirmación, panel de inscriptas).

**Fuera de esta entrega:** cursada (clases, Meet, grabaciones, asistencia, entregas), cobro de cuotas desde el campus, certificados, alta de otras escuelas, Stripe, factura electrónica, WhatsApp.

---

## 1. Decisiones técnicas

- **Repo nuevo**, monorepo `backend/` + `frontend/` + `docker-compose.yml`. Mismo stack que TuClub: Python 3.12, Django 5, DRF, Celery + Redis, PostgreSQL 16, React 18 + Vite + Tailwind.
- **Autenticación por sesión de Django + CSRF**, no JWT en `localStorage` (es el problema ADC-22 de TuClub). El SPA y la API se sirven desde el mismo dominio (`/api/` proxeado por nginx), así que la cookie de sesión `HttpOnly` + `SameSite=Lax` alcanza. El frontend manda `X-CSRFToken` en cada método no seguro.
- **Multi-escuela preparado, no implementado:** existe el modelo `Escuela` y todo cuelga de él, pero hay una sola escuela (Sapikuna) creada por un comando de seed. No hay subdominios ni selección de escuela.
- **Contenedores sin root** (lección ADC-23): el Dockerfile crea un usuario sin privilegios y corre con él.
- **Docs de la API** (`/api/schema/`, `/api/docs/`) con el mismo patrón `EXPONER_DOCS_API` de TuClub: no registradas en producción, autenticadas en el resto.
- **El dinero se calcula siempre en el backend.** El frontend nunca manda montos: manda ids (edición, plan) y el backend resuelve precios.
- **Mercado Pago:** Checkout Pro (preferencia) para el primer pago. Confirmación **solo por webhook** con validación de firma e idempotencia. La vuelta del navegador (`back_urls`) nunca confirma nada: la pantalla de resultado consulta el estado al backend.
- **Gestión de cursos, ediciones y planes** por Django Admin en esta entrega (no hace falta pantalla propia todavía).

## 2. Modelos

### `escuelas.Escuela`
`nombre`, `slug` (único), `email_contacto`, `whatsapp` (blank), `activa` (default True), `created_at`.

### `cursos.Curso`
`escuela` (FK, PROTECT), `nombre`, `slug` (único por escuela), `bajada` (texto corto), `descripcion` (texto largo), `modalidad` (`virtual` | `hibrida` | `presencial`), `publicado` (bool), timestamps.

### `cursos.Edicion`
`curso` (FK, PROTECT), `nombre` (ej. "Cohorte abril 2027"), `slug` (único global, usado en la URL pública), `fecha_inicio`, `fecha_fin`, `cupo` (PositiveInteger, **null = sin límite**), `inscripcion_abierta` (bool), `cierre_inscripcion` (datetime, null), `lugar_presencial` (texto, blank), `minutos_reserva_pago` (default 60: cuánto tiempo retiene un lugar una inscripción con pago pendiente), `horas_reserva_lugar_ofrecido` (default 48: reserva de un lugar ofrecido a la lista de espera). Ambos con mínimo 1.

Propiedad/servicio `lugares_ocupados(edicion)` = inscripciones `confirmada` + inscripciones `pendiente_pago` cuya reserva no venció.

### `cursos.PlanPago`
`edicion` (FK, CASCADE), `nombre` (ej. "Matrícula + cuotas"), `descripcion` (blank), `moneda` (`ARS` | `USD`), `tipo` (`unico` | `matricula_cuotas` | `cuotas`), `monto_matricula` (Decimal, null; obligatorio solo en `matricula_cuotas`), `monto_cuota` (Decimal), `cantidad_cuotas` (PositiveSmallInteger; 1 en `unico`), `fecha_primera_cuota` (date, null; obligatoria si hay más de una cuota), `dia_vencimiento` (1–28, default 10), `activo`, `orden`.

`clean()` valida la coherencia entre `tipo`, montos y cantidad de cuotas. Servicio `monto_primer_pago(plan)`: matrícula si `matricula_cuotas`; si no, la primera cuota (o el pago único).

### `inscripciones.Inscripcion`
`alumna` (FK `Usuario`, PROTECT), `edicion` (FK, PROTECT), `plan` (FK `PlanPago`, PROTECT), `estado` (`pendiente_pago` | `confirmada` | `lista_espera` | `vencida` | `cancelada`), `reserva_vence_en` (datetime, null), `confirmada_en` (datetime, null), datos de la inscripción: `documento`, `telefono`, `pais`, `provincia_ciudad`, `experiencia_previa` (`ninguna` | `algo` | `mucha`), `como_nos_conocio` (choices + `otro`), `acepto_terminos_en` (datetime), timestamps.

Constraint: `UniqueConstraint(fields=["alumna","edicion"], condition=Q(estado__in=["pendiente_pago","confirmada","lista_espera"]), name="una_inscripcion_activa_por_edicion")`. Re-inscribirse después de `vencida` o `cancelada` está permitido.

### `pagos.Pago`
`inscripcion` (FK, PROTECT), `concepto` (`pago_unico` | `matricula` | `cuota`), `numero_cuota` (null salvo `cuota`), `monto`, `moneda`, `vencimiento` (date, null), `estado` (`pendiente` | `aprobado` | `rechazado` | `vencido` | `cancelado`), `external_reference` (único: `insc-{inscripcion_id}-pago-{id}`), `mp_preference_id` (único, null), `mp_payment_id` (null), `aprobado_en` (null), timestamps.

### `pagos.ConfiguracionMercadoPago`
Copiado de TuClub (singleton con `public_key`, `access_token`, `webhook_secret`, `notification_url`), con un `OneToOneField` a `Escuela` para que en el futuro cada escuela tenga su cuenta. Credenciales nunca expuestas por la API (solo se gestionan por Django Admin).

## 3. Reglas de negocio

1. **Crear inscripción** (`inscripciones/services.py::crear_inscripcion`), dentro de `transaction.atomic()` con `select_for_update()` sobre la `Edicion` (evita vender el mismo lugar dos veces, la misma condición de carrera que ADC-19 en TuClub):
   - 400 si la edición no tiene `inscripcion_abierta`, si pasó `cierre_inscripcion` o si el plan no pertenece a la edición o no está activo.
   - 409 `inscripcion_existente` si la alumna ya tiene una inscripción activa en esa edición.
   - Con lugar disponible (o `cupo` null): estado `pendiente_pago`, `reserva_vence_en = ahora + minutos_reserva_pago`, se crea el primer `Pago` (`pago_unico` o `matricula`, o la cuota 1 si el plan es solo cuotas) y su preferencia de Mercado Pago.
   - Sin lugar: estado `lista_espera`, sin pago.
2. **Webhook aprobado** (idempotente: si el `Pago` ya está `aprobado`, no hace nada):
   - `Pago` → `aprobado`, guarda `mp_payment_id` y `aprobado_en`.
   - Si es el primer pago: `Inscripcion` → `confirmada`, `confirmada_en`; se generan los `Pago` `cuota` restantes como `pendiente` con `vencimiento` mensual desde `fecha_primera_cuota` en `dia_vencimiento`.
   - **Pago aprobado sobre una inscripción ya vencida:** se confirma igual si todavía hay lugar; si no hay lugar, la inscripción queda `confirmada` igual (la persona ya pagó) y se notifica a la escuela por email para que decida. Nunca se pierde un pago.
   - El monto aprobado por Mercado Pago se compara con `Pago.monto`; si no coincide, no se confirma y se registra el error (log + email a la escuela).
3. **Webhook rechazado:** `Pago` → `rechazado`; la inscripción sigue `pendiente_pago` hasta que venza la reserva. La alumna puede reintentar (genera una preferencia nueva sobre el mismo `Pago`).
4. **Expiración** (tarea Celery cada 5 minutos): inscripciones `pendiente_pago` con `reserva_vence_en` pasada → `vencida`, y su pago pendiente → `vencido`. Libera el lugar.
5. **Lista de espera:** la escuela, desde el panel, puede "ofrecer el lugar" a una inscripción en `lista_espera` si hay lugar: pasa a `pendiente_pago` con una reserva nueva de `horas_reserva_lugar_ofrecido` (48 h por defecto: la persona se entera por email), se crea el primer pago y se envía un email con el link para pagar. Se puede ofrecer aunque la inscripción esté cerrada (para cubrir bajas). Decisiones de la escuela del 12/12/2026.
6. **Cancelar** (escuela): cualquier inscripción no `cancelada` → `cancelada`; sus pagos `pendiente` → `cancelado`. Los pagos aprobados no se tocan (las devoluciones se hacen por fuera en esta entrega).

## 4. API

Todas bajo `/api/v1/`. Errores con `{"code": "...", "detail": "..."}`.

**Pública (sin login):**
- `GET publico/ediciones/{slug}/` → curso (nombre, bajada, descripción, modalidad), edición (fechas, lugar presencial, inscripción abierta), planes activos con montos, y `hay_lugar` (bool). Nunca expone el cupo exacto ni datos de otras inscriptas.

**Cuenta:**
- `GET auth/csrf/` (setea la cookie CSRF), `POST auth/registro/` (nombre, apellido, email, contraseña; el email es el usuario), `POST auth/login/`, `POST auth/logout/`, `GET auth/me/` (incluye los `puede_*` de permisos, mismo patrón que TuClub).
- Rate limit en login y registro (mismo `ScopedRateThrottle` con cache Redis que TuClub).

**Alumna (logueada):**
- `POST inscripciones/` `{edicion, plan, documento, telefono, pais, provincia_ciudad, experiencia_previa, como_nos_conocio, acepta_terminos}` → 201 con la inscripción y `checkout_url` (el `init_point` de Mercado Pago) si quedó `pendiente_pago`.
- `GET inscripciones/mias/`, `GET inscripciones/{id}/` (solo las propias; ajenas → 404).
- `POST inscripciones/{id}/reintentar_pago/` → nueva preferencia sobre el pago pendiente (409 si la reserva venció).

**Mercado Pago:**
- `POST pagos/webhook/mercadopago/` — `AllowAny`, sin autenticación, valida firma (`x-signature`, `x-request-id`), idempotente. Responde 200 rápido y procesa; firma inválida → 401 sin procesar nada.

**Escuela (permisos granulares, doble resguardo: 403 en la API + opción ausente en la UI):**
- `inscripciones.puede_ver_inscripciones`: `GET escuela/inscripciones/?edicion=&estado=&search=` (paginado), `GET escuela/inscripciones/resumen/?edicion=` (lugares ocupados, cupo, confirmadas, pendientes, lista de espera).
- `inscripciones.puede_exportar_inscripciones`: `GET escuela/inscripciones/exportar/?edicion=` → CSV (UTF-8 con BOM, separador `;` para Excel en español). Sin dependencias nuevas.
- `inscripciones.puede_gestionar_inscripciones`: `POST escuela/inscripciones/{id}/ofrecer_lugar/`, `POST escuela/inscripciones/{id}/cancelar/`.

## 5. Emails (Celery, backend de consola en dev)

1. Inscripción recibida, pago pendiente (con link para pagar y hora de vencimiento de la reserva).
2. Inscripción confirmada (plan, monto pagado, próximas cuotas).
3. Quedaste en lista de espera.
4. Se liberó un lugar (con link para pagar).
5. A la escuela: nueva inscripción confirmada; pago aprobado con diferencia de monto o sin lugar.

Textos en español rioplatense, cortos, con el nombre de la escuela y su contacto.

## 6. Frontend

Seguir el canvas de diseño (colores, tipografías Bricolage Grotesque + Inter, componentes):

- `/`: página pública de la cohorte destacada (`EDICION_DESTACADA` en `frontend/src/config/sitio.js`, hoy `diplomatura-2027`). El contenido largo (programa, dirección, avales) puede vivir en el código del frontend en esta entrega; los datos que cambian (fechas, planes, montos, `hay_lugar`) vienen de la API pública.
- `/inscripcion/:slugEdicion`: registro o login (si no hay sesión) + datos + elección de plan + resumen + aceptar términos + "Pagar con Mercado Pago" (redirige a `checkout_url`). Si queda en lista de espera, mensaje claro en vez de redirigir.
- `/inscripciones/:id/resultado`: destino de las `back_urls`. Consulta `GET inscripciones/{id}/` cada 3 s por hasta 60 s: confirmada → pantalla de confirmación; rechazado → botón reintentar; sigue pendiente → "Estamos esperando la confirmación de Mercado Pago, te avisamos por email".
- `/mis-inscripciones`: mis inscripciones con estado y pagos. `/ingresar`: login (el `?siguiente=` solo acepta rutas internas).
- `/panel`: panel de la escuela (resumen + tabla + filtros por estado + búsqueda + exportar + acciones), gateado por permisos.
- **(Bloque 8, pendiente)** Páginas legales: política de privacidad, términos de la inscripción (con link desde el checkbox de aceptación) y **botón de arrepentimiento** (link visible en el footer de todas las páginas; formulario que envía un email a la escuela y uno de constancia a la persona).
- Responsive: todo usable en el celular.

## 7. Seed

Comando `python manage.py seed_sapikuna`, idempotente: crea la escuela Sapikuna, el curso "Diplomatura en Formación Integral en Telar" (modalidad híbrida), la edición "Cohorte abril 2027" con fechas de ejemplo, y tres planes con montos de ejemplo (`[VALOR]` se reemplaza por números claramente ficticios, ej. 1.00, para que nadie los confunda con precios reales). Los valores reales se cargan después por Django Admin.

## 8. Criterios de aceptación (tests)

Nombrados `test_should_<resultado>_when_<condición>`:

- Inscripción con lugar → `pendiente_pago`, un `Pago` con el monto del plan (nunca del request) y `checkout_url`.
- Inscripción sin lugar → `lista_espera`, sin pago.
- Dos inscripciones simultáneas por el último lugar (threads + `django_db(transaction=True)`, mismo patrón que `test_superposicion_constraint.py` de TuClub) → una `pendiente_pago`, la otra `lista_espera`.
- Segunda inscripción activa de la misma alumna en la misma edición → 409.
- Webhook con firma inválida → 401 y nada cambia.
- Webhook aprobado → pago aprobado, inscripción confirmada y cuotas generadas con los vencimientos correctos.
- El mismo webhook dos veces → mismo resultado, sin cuotas duplicadas.
- Webhook con monto distinto → no confirma.
- Pago aprobado sobre una inscripción vencida → confirmada igual y email a la escuela.
- Tarea de expiración → vence solo las reservas pasadas y libera el lugar.
- Endpoints de escuela sin permiso → 403; con permiso → 200. Alumna pidiendo una inscripción ajena → 404.
- API pública no expone cupo exacto ni datos personales.
- CSV exportado se abre bien (BOM, `;`) y respeta los filtros.
- Frontend: la pantalla de resultado nunca muestra "confirmada" sin que el backend lo diga.


## Adelanto de la entrega 2: cuotas (bloque 10, diciembre 2026)

Antes de abrir la inscripción se adelantó lo mínimo para cobrar las cuotas (la primera vence el 10/04/2027):

- `POST /api/v1/pagos/{id}/pagar/`: link de Mercado Pago para una cuota propia de una inscripción confirmada (sin vencimiento del link; si el intento anterior fue rechazado, link nuevo). La cuota se confirma solo por webhook, como el resto. Cualquier cuota impaga se puede pagar en cualquier orden.
- "Mis inscripciones" muestra cada cuota con botón "Pagar" y marca las vencidas.
- Tarea diaria (10 h, hora de Argentina): aviso por email 5 días antes de cada vencimiento y otro al día siguiente si sigue impaga; cada aviso sale una sola vez. Constancia por email al acreditarse una cuota.
- El resumen del panel muestra la cantidad de cuotas vencidas sin pagar.
- Queda para la entrega 2: política ante cuotas impagas (definición de la escuela), intereses o recargos, y el campus.
