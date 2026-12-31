# Actividades, entregas y notificaciones

Pedido del 2026-12-31 (y de Marisa, audio 12.54: que las alumnas suban su proceso).

## Decisiones de la escuela
- Las entregas las ven **solo la alumna que entregó y la escuela**. No hay galería entre compañeras.
- Dos resultados: **aprobada** o **para rehacer**. Sin nota.
- Se puede entregar después de la fecha límite: queda marcada **"fuera de término"**.

## 1. Actividades (escuela)
- Cada actividad cuelga de un módulo: título, consigna y fecha límite opcional (vale hasta el final de ese día, hora de Argentina). Permiso: `campus.puede_gestionar_campus`, el mismo de clases y material.
- La alumna la ve si está publicada y su módulo ya se habilitó (`disponible_desde`), igual que el material.
- Una actividad con entregas no se borra (409): se oculta. Tampoco se borra un módulo que tenga entregas.
- Se anuncia una sola vez, en la campanita, cuando la alumna la puede ver: al publicarla, al habilitar el módulo o el día que abre (tarea diaria). Quien se confirma después no recibe ese aviso, pero la ve en Mi formación.
- Ocultar una actividad la saca para quienes no entregaron. Quien ya entregó la sigue viendo, con su devolución.

## 2. Entregas (alumna)
- Solo inscriptas confirmadas de la cohorte; para cualquier otra persona, 404.
- Una entrega por alumna y actividad: comentario y hasta 10 archivos (JPG, PNG o PDF, 15 MB cada uno). Hace falta al menos un archivo o un comentario.
- Las fotos se achican y pierden los metadatos (ubicación GPS), como el resto de los archivos (`docs/archivos.md`).
- Puede cambiarla mientras no esté aprobada. Si estaba "para rehacer", vuelve a "entregada" y la devolución anterior queda a la vista.
- "Fuera de término" compara la fecha límite con la última versión **anterior a la primera corrección**: rehacer algo que se entregó a tiempo no la marca tarde. Si la escuela corre la fecha, se recalcula solo.
- Tope de 500 MB de archivos por alumna y 100 subidas por hora.

- Si una alumna pide que se borren sus datos, sus entregas se borran desde Django Admin y los archivos, con la limpieza diaria.

## 3. Corrección (escuela)
- Por actividad: quién entregó, qué falta corregir y quién no entregó.
- "Para rehacer" exige una devolución escrita; "aprobada", no.
- Si la alumna volvió a entregar mientras la escuela corregía, 409: se corrige lo último, nunca una versión que ya no está.

## 4. Avisos
| Qué pasa | Campanita | Email |
|---|---|---|
| Actividad nueva | alumnas | no |
| Entrega (la primera y cada vez que rehace) | equipo de la escuela | un resumen por día (19 h) al email de contacto |
| Devolución | alumna | alumna |
| Cambio en una clase | alumnas | alumnas (ya existía) |

- La campanita muestra los últimos 20 avisos y cuántos hay sin leer. Abrirla los marca como leídos. Se borran a los 180 días.
- "Equipo de la escuela": cuentas activas con `campus.puede_gestionar_campus`.

## Fuera de esta entrega
Avisos que suenan en el celular (push), recordatorio antes de la fecha límite, galería compartida, actividades en los talleres asincrónicos.
