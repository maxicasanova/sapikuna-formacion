# Spec: talleres asincrónicos (a tu ritmo)

**Estado:** decisiones de la escuela tomadas (sección 9), salvo el botón de arrepentimiento para contenido digital (9.4), que bloquea publicar la venta pero no la entrega 1.

**Objetivo:** vender y dar acceso a los talleres asincrónicos de Sapikuna desde la plataforma, en lugar del circuito actual (formulario de Google, comprobante de pago y acceso manual a una lista privada de YouTube).

**Cómo funciona hoy** (relevado el 13/12/2026 sobre el formulario de "Caracolillo en faz de trama" y el canal "Sapikuna - talleres virtuales"):
- Hay unos 12 talleres. Cada uno es una lista de YouTube con un video de presentación y de 4 a 10 clases, por ejemplo Caracolillo, Coiling textil, Joyería textil, Krokbragd simple y avanzado, Torzal de trama, Tramas flotantes, Iniciarse en el tapiz de faz de trama y Manejo del color.
- Cada taller se vende por separado y la escuela también ofrece packs de varios talleres.
- El nivel se indica con ovillos (🧶 a 🧶🧶🧶🧶). Algunos piden conocimientos previos; cada taller es una técnica independiente, así que los requisitos son un aviso y no un bloqueo.
- La persona completa el formulario (nombre, email, país y ciudad), paga por fuera y manda el comprobante.
- La escuela comparte los videos privados de YouTube uno por uno con el email de cada alumna y le manda un PDF. Las consultas son por email.

**Fuera de esta spec:** progreso por clase, certificados, comentarios, cupones de descuento, cuotas, hosting de video pago (Vimeo, Bunny), factura electrónica y cobros fuera de Mercado Pago.

---

## 1. Decisiones

- **Un taller no es una cohorte.** No tiene fechas, cupo, reserva de lugar ni lista de espera. Por eso no se reutilizan `Edicion` ni `Inscripcion`: el taller tiene sus propios modelos (app nueva `talleres`), y la diplomatura por cohorte queda como está.
- **Lo que da derecho a ver un taller es un `Acceso`**, venga de una compra, de un pack o de la escuela a mano. "Mis talleres" y el contenido solo miran `Acceso`.
- **Pagos con la misma regla que la diplomatura:** monto calculado en el backend a partir del id del taller o pack; se confirma solo por webhook, con firma e idempotencia; la vuelta del navegador nunca confirma nada. Se reutiliza `pagos.Pago` y el procesamiento del webhook, en lugar de duplicarlos (ver 2.6).
- **Solo Mercado Pago y en pesos.** Quien elige un país distinto de Argentina no ve el botón de pago: envía una **solicitud** a la escuela, que arregla el pago por fuera y le da el acceso a mano.
- **Videos en YouTube, insertados en la plataforma** con `youtube-nocookie.com`. Un video **privado** no se puede insertar en otra página, así que la escuela tiene que pasar los videos de cada taller a **"no listado"**. Riesgo aceptado: quien tenga el link de un video lo puede ver y compartir, igual que hoy; ningún servicio evita la grabación de pantalla.
- **Acceso a mano:** la escuela puede dar acceso a cualquier email. Sirve para las alumnas actuales (que ya pagaron por fuera), las del exterior y cualquier excepción.

## 2. Modelos (app `talleres`)

### 2.1 `Taller`
`escuela` (FK, PROTECT), `nombre`, `slug` (único por escuela), `bajada`, `descripcion`, `nivel` (1–4, los ovillos), `requisitos` (texto, blank: aviso visible en la página), `video_presentacion` (URL de YouTube, blank: público), `precio` (Decimal), `moneda` (`ARS`), `publicado` (bool), `orden`, timestamps.

### 2.2 `Leccion`
`taller` (FK, CASCADE), `titulo`, `descripcion` (blank), `video` (URL de YouTube), `duracion_minutos` (null), `orden`.
De la URL se guarda y valida solo el id del video. Solo se aceptan `youtube.com` y `youtu.be`.

### 2.3 `MaterialTaller`
`taller` (FK, CASCADE), `leccion` (FK, null: material general del taller), `titulo`, `archivo` (FK `archivos.Archivo`, PROTECT) o `url`, nunca los dos, `orden`. Reutiliza la subida de archivos existente (PDF hasta el máximo de `docs/archivos.md`).

### 2.4 `Pack`
`escuela`, `nombre`, `slug`, `descripcion`, `talleres` (M2M a `Taller`, al menos 2), `precio`, `moneda`, `publicado`, `orden`.
El precio es fijo y lo pone la escuela; la plataforma no calcula descuentos.

### 2.5 `Acceso`
`alumna` (FK `Usuario`, PROTECT), `taller` (FK, PROTECT), `origen` (`compra` | `manual`), `compra` (FK, null), `otorgado_por` (FK `Usuario`, null: la escuela cuando es manual), `otorgado_en`, `revocado_en` (null), `revocado_por` (null), `nota` (blank: por qué se dio a mano).
Constraint: un solo acceso vigente (sin `revocado_en`) por alumna y taller.

### 2.6 `Compra` y pagos
`Compra`: `alumna`, `taller` (FK, null) o `pack` (FK, null), exactamente uno de los dos (constraint); `estado` (`pendiente_pago` | `pagada` | `cancelada`); `pais`, `ciudad`; `acepto_terminos_en`; `pagada_en`; timestamps.

`pagos.Pago` suma `compra` (FK, null) y un constraint de que tiene exactamente una de `inscripcion` o `compra`. Es una **migración nueva que agrega columnas**: no borra ni transforma datos. `external_reference` para compras: `compra-{compra_id}-pago-{id}`. El webhook decide por el prefijo qué servicio confirma.

### 2.7 `SolicitudExterior`
`escuela`, `nombre`, `email`, `pais`, `ciudad`, `taller` o `pack`, `mensaje` (blank), `atendida` (bool), `alumna` (FK, null: si estaba logueada), timestamps.

## 3. Reglas de negocio (`talleres/services.py`)

1. **Comprar** (taller o pack, logueada):
   - 400 si no está publicado; 409 `ya_tiene_acceso` si es un taller que ya tiene.
   - **Pack con talleres que ya tiene:** se permite y se avisa antes de pagar cuáles ya tiene (decisión 9.3).
   - País distinto de Argentina → 409 `pais_exterior`: el frontend ofrece la solicitud. La regla vive en el backend; el frontend solo la refleja.
   - Crea la `Compra` `pendiente_pago`, un `Pago` con el precio del taller o pack leído de la base y la preferencia de Mercado Pago. Sin reserva ni vencimiento: no hay cupo que liberar.
   - Si ya hay una compra pendiente del mismo taller o pack, se reutiliza (un link nuevo sobre el mismo pago) en vez de crear otra.
2. **Webhook aprobado:** con firma validada, idempotente y comparando el monto como en la diplomatura. `Pago` → `aprobado`, `Compra` → `pagada` y un `Acceso` por cada taller (por cada taller del pack, salteando los que ya tiene vigentes). Emails a la alumna y a la escuela. Si la compra estaba cancelada, se registra el pago y se avisa a la escuela, igual que en la diplomatura.
3. **Webhook rechazado:** `Pago` → `rechazado`; la alumna puede reintentar desde "Mis talleres".
4. **Dar acceso a mano** (escuela): email, taller(s) y una nota.
   - Si no hay cuenta con ese email, se crea una sin contraseña utilizable y se manda el email de "elegí tu contraseña" (mismo token de un solo uso que la recuperación de contraseña).
   - Si ya tiene acceso vigente a un taller, no se duplica.
5. **Quitar acceso** (escuela): marca `revocado_en` y `revocado_por`. No toca pagos; las devoluciones se hacen por fuera.
6. **Solicitud del exterior:** sin login obligatorio y con límite por IP, igual que "Avisame cuando abra". Email a la escuela con los datos y constancia a la persona. En el panel, "Dar acceso" la precompleta y la marca atendida.
7. **Ver contenido:** las lecciones con su video y el material solo se devuelven a quien tiene un acceso vigente al taller; a cualquier otra persona, 404. La página pública muestra títulos y duración de las clases, nunca los links.

## 4. API (`/api/v1/`)

**Pública:**
- `GET publico/talleres/`: talleres y packs publicados (nombre, bajada, nivel, precio, cantidad de clases y duración total).
- `GET publico/talleres/{slug}/` y `GET publico/packs/{slug}/`: detalle con requisitos, video de presentación y títulos de las clases.
- `POST publico/escuelas/{slug}/solicitudes-exterior/` (rate limit por IP).

**Alumna:**
- `POST talleres/compras/` `{taller}` o `{pack}`, `{pais, ciudad, acepta_terminos}` → 201 con `checkout_url`.
- `POST talleres/compras/{id}/reintentar_pago/`.
- `GET talleres/mios/` y `GET talleres/mios/{slug}/`: contenido con lecciones, ids de video y material. Sin acceso vigente → 404.
- `GET talleres/materiales/{id}/archivo/`: descarga protegida, como el material de la diplomatura.

**Escuela** (doble resguardo: 403 en la API y la opción ausente en la UI; cada permiso expuesto en `/auth/me/` como `puede_*`):
- `talleres.puede_gestionar_talleres`: alta y edición de talleres, lecciones, material y packs.
- `inscripciones.puede_ver_inscripciones`: lista de accesos y compras por taller, solicitudes del exterior.
- `inscripciones.puede_gestionar_inscripciones`: dar y quitar acceso, marcar solicitudes atendidas.
- `inscripciones.puede_exportar_inscripciones`: CSV de accesos (mismo formato que el de inscriptas).

## 5. Emails

1. Compra confirmada: taller(s) y link a "Mis talleres".
2. Te dimos acceso: link a "Mis talleres" y, si la cuenta es nueva, link para elegir la contraseña.
3. Solicitud recibida: constancia a la persona y aviso a la escuela con sus datos.
4. A la escuela: nueva compra; pago con monto distinto; pago sobre una compra cancelada.

## 6. Frontend

- `/talleres`: catálogo con talleres y packs (nivel en ovillos, precio, cantidad de clases).
- `/talleres/:slug`: descripción, video de presentación, requisitos destacados como aviso, lista de clases y "Comprar". `/talleres/packs/:slug`: qué incluye y cuánto se ahorra frente a comprarlos por separado (calculado en el backend).
- **Comprar:** cuenta (registro o login), país y ciudad, términos y "Pagar con Mercado Pago". Si el país no es Argentina, el botón se reemplaza por el formulario de solicitud. Pide menos datos que la diplomatura: sin DNI, teléfono ni experiencia.
- `/mis-talleres` y `/mis-talleres/:slug`: lista de clases con el video insertado, PDFs y un botón "Consultar por email" a la escuela. Usable en el celular, que hoy no se puede con la lista privada.
- **Panel:** sección "Talleres" (edición de talleres, lecciones, material y packs), "Accesos" por taller (dar y quitar, CSV) y "Solicitudes del exterior".
- Encabezado: link a "Talleres" en todas las páginas públicas.

## 7. Carga inicial y migración de alumnas

- La escuela pasa a "no listado" los videos de cada taller y los carga en el panel. Un comando puede leer una lista de YouTube y crear las lecciones con título y orden, pero necesita una clave de la API de YouTube (credencial: se pregunta antes).
- Las alumnas que ya compraron (menos de 20) se cargan con "Dar acceso", de a una (decisión 9.5).

## 8. Criterios de aceptación (tests)

- Comprar un taller → compra `pendiente_pago` y pago con el precio de la base, nunca el del request.
- Comprar un taller que ya tiene → 409; un pack con talleres que ya tiene → solo crea los accesos que faltan.
- País distinto de Argentina → 409 `pais_exterior`, sin pago ni preferencia.
- Webhook aprobado de una compra → accesos creados; el mismo webhook dos veces → sin accesos duplicados; firma inválida → 401 y nada cambia; monto distinto → no da acceso.
- Sin acceso vigente → 404 en el contenido y en la descarga del material; con acceso revocado → 404.
- La API pública nunca devuelve ids de video de las clases.
- Dar acceso a un email sin cuenta → crea la cuenta y manda el link de contraseña; dos veces → un solo acceso.
- Endpoints de escuela sin permiso → 403; la UI no muestra la opción.
- Pago aprobado de una inscripción a la diplomatura → sigue funcionando igual (regresión del webhook compartido).

## 9. Decisiones de la escuela (13/12/2026)

1. **Duración del acceso:** para siempre. `Acceso` no tiene vencimiento; solo se corta si la escuela lo quita.
2. **Consultas:** por email, como hoy, con un botón "Consultar por email" en cada taller.
3. **Packs con talleres que ya tiene:** se permite con un aviso antes de pagar, al precio fijo del pack.
4. **Botón de arrepentimiento en contenido digital: SIN RESOLVER.** El derecho de 10 días puede tener reglas distintas cuando el contenido se entrega al instante. **Bloquea abrir la venta (entrega 2), no la entrega 1.** Hasta resolverlo, la entrega 2 se puede construir pero no publicar.
5. **Alumnas actuales a migrar:** menos de 20. Alcanza con "Dar acceso" de a una; no hace falta importar un CSV.
6. **Dónde aparecen:** link en el encabezado de todas las páginas públicas; la página principal sigue siendo la de la diplomatura. El texto exacto del link se define después ("Talleres" provisorio).
7. **Precios del exterior:** fuera de la plataforma; los arregla la escuela al responder la solicitud.

## 10. Entregas propuestas

1. **Talleres, contenido y acceso a mano:** modelos, panel de talleres y lecciones, catálogo público, "Mis talleres", dar y quitar acceso, y solicitudes del exterior. Ya sirve para migrar a las alumnas actuales sin cobrar nada nuevo. Como todavía no hay venta con Mercado Pago, en esta entrega **el botón de cada taller y pack es el formulario de pedido para todas las personas** (no solo las del exterior): la escuela responde por email con el precio y la forma de pago, y da el acceso cuando se acredita, igual que hoy. En la entrega 2, las personas de Argentina pasan a comprar con Mercado Pago y el pedido queda para el exterior.
2. **Venta con Mercado Pago:** compra de talleres y packs, extensión de `Pago` y del webhook, y emails de compra. No se publica hasta resolver 9.4.
