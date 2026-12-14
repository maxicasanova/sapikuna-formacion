# Textos legales: BORRADOR pendiente de revisión

Estado: **pendiente de revisión por la escuela y su asesoría legal** (decisión del 12/12/2026).
Mientras no se revisen, `LEGALES_REVISADOS = false` en `frontend/src/config/sitio.js` y las páginas muestran un aviso visible de borrador.

Los borradores los armó Claude (no es asesoramiento legal) a partir de la normativa vigente a diciembre de 2026:
- Ley 24.240 de Defensa del Consumidor, art. 34 (revocación en ventas a distancia: 10 días corridos) y Código Civil y Comercial, art. 1110.
- Resolución SCI 424/2020 (botón de arrepentimiento: link de acceso fácil y directo desde la página de inicio, sin exigir registración, código de identificación dentro de las 24 h).
- Ley 25.326 de Protección de los Datos Personales (sigue vigente; hay proyectos de reemplazo en el Congreso, sin sanción). La política incluye las dos leyendas de la Disposición 10/2008 (derecho de acceso gratuito cada seis meses y atribución de la AAIP).

## Archivos
- `frontend/src/pages/Privacidad.jsx`: política de privacidad.
- `frontend/src/pages/Terminos.jsx`: términos de la inscripción.
- `frontend/src/pages/Arrepentimiento.jsx`: texto del botón de arrepentimiento.
- `backend/arrepentimientos/templates/emails/*.txt`: constancia a la persona y aviso a la escuela.

## Qué tiene que completar o decidir la escuela
- [ ] Razón social o nombre del titular, CUIT y domicilio.
- [ ] Email de contacto para datos personales y reclamos.
- [ ] Plazo de conservación de los datos.
- [ ] Política ante cuotas impagas.
- [ ] **Validar** la política de bajas y devoluciones después de los 10 días (punto 5 de los términos). Se cargó el 13/12/2026 la propuesta elegida, armada a partir de lo que hace el mercado (UTN, Austral, Di Tella, UADE, UAP):
  - Antes del inicio de la cohorte: se devuelve lo pagado menos la matrícula.
  - Después del inicio: no se devuelve lo ya pagado y la baja cancela las cuotas restantes.
  - Si la escuela no dicta la formación o cancela la inscripción: devolución total (ya estaba en el punto 6).
  - A confirmar con la asesoría:
    - que retener la matrícula sea válido frente a la Ley 24.240;
    - qué se retiene antes del inicio en los planes sin matrícula: pago único (UNICO) y solo cuotas (CUOTAS). Solo MATRICULA_CUOTAS tiene matrícula;
    - el canal para pedir la baja: hoy dice "escribiéndole a la escuela", y la plataforma no tiene un botón propio.
- [ ] Condiciones de aprobación y certificación.
- [ ] Fecha de última actualización.
- [ ] Confirmar con la asesoría la leyenda obligatoria de la AAIP (Disposición 10/2008) en la política de privacidad, y si corresponde inscribir la base de datos en el Registro Nacional de Bases de Datos.
- [ ] Confirmar con la asesoría desde cuándo corren los 10 días de revocación (¿desde la reserva o desde la acreditación del primer pago?). El borrador dice "desde que se celebró el contrato" y aclara el corrimiento al día hábil siguiente (CCyC art. 1110).
- [ ] No agregar excepciones al derecho de revocación (por ejemplo, "si la cursada ya empezó") sin respaldo legal: el CCyC no prevé una excepción general para servicios ya iniciados.
- [ ] Confirmar el texto sobre jurisdicción.
- [ ] Confirmar si el link al botón de arrepentimiento en el pie alcanza como "lugar destacado" o si conviene sumarlo al encabezado.
- [ ] Definir cuánto tiempo se guardan las solicitudes de arrepentimiento (las borra un superusuario desde el admin si alguien pide la supresión).

## Cuando estén aprobados
1. Reemplazar los textos entre corchetes y ajustar lo que pida la asesoría.
2. Poner `LEGALES_REVISADOS = true` en `frontend/src/config/sitio.js` (saca el aviso de borrador).
3. Tildar los puntos de esta lista y anotar la fecha de aprobación.
