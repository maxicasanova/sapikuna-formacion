import { Link } from "react-router-dom";
import PaginaLegal from "../components/PaginaLegal";

// BORRADOR pendiente de revisión legal (docs/legales/PENDIENTE-REVISION.md).
// Los datos entre corchetes los completa la escuela.
export default function Terminos() {
  return (
    <PaginaLegal titulo="Términos de la inscripción" actualizado="[FECHA]">
      <p>
        Estos términos rigen la inscripción a las formaciones que ofrece [RAZÓN SOCIAL O NOMBRE DEL TITULAR], CUIT [CUIT], con domicilio en
        [DOMICILIO] (en adelante, "la escuela", Sapikuna — Taller &amp; Estudio Textil). Al inscribirte declarás haberlos leído y aceptado.
      </p>

      <h2>1. La formación</h2>
      <p>
        Cada formación indica en su página las fechas, la modalidad (encuentros presenciales, clases sincrónicas virtuales y seguimiento
        asincrónico), el programa y los requisitos para cursar. La escuela puede ajustar el calendario por razones de fuerza mayor y lo avisa con anticipación.
      </p>

      <h2>2. Reserva de lugar y confirmación</h2>
      <ul>
        <li>Al completar la inscripción con lugar disponible, tu lugar queda reservado durante el plazo que se muestra en pantalla mientras realizás el primer pago.</li>
        <li>La inscripción queda confirmada cuando Mercado Pago acredita el primer pago. Si la reserva vence sin pago acreditado, el lugar se libera.</li>
        <li>Si el cupo está completo, quedás en lista de espera sin pagar nada. Si se libera un lugar, te escribimos con un link de pago y una nueva reserva.</li>
      </ul>

      <h2>3. Precios y formas de pago</h2>
      <ul>
        <li>Los valores son los publicados al momento de inscribirte y se pagan por Mercado Pago.</li>
        <li>En los planes en cuotas, las cuotas vencen mensualmente en las fechas que figuran en tu inscripción. [POLÍTICA ANTE CUOTAS IMPAGAS A DEFINIR POR LA ESCUELA].</li>
        <li>Los pagos desde el exterior se realizan en dólares estadounidenses según el plan publicado.</li>
      </ul>

      <h2>4. Derecho de arrepentimiento</h2>
      <p>
        Por tratarse de una contratación a distancia, tenés derecho a revocar la aceptación dentro de los 10 días corridos desde que se
        celebró el contrato [A CONFIRMAR CON LA ASESORÍA: desde la acreditación del primer pago]; si el último día no es hábil, el plazo se
        extiende al siguiente día hábil. Es sin costo ni necesidad de explicar el motivo (artículo 34 de la Ley 24.240 y artículo 1110 del Código Civil y Comercial).
        Podés hacerlo con el <Link to="/arrepentimiento">botón de arrepentimiento</Link>, sin necesidad de iniciar sesión. Te damos un código
        de identificación del pedido y la escuela te devuelve lo pagado por el mismo medio.
      </p>

      <h2>5. Bajas y devoluciones fuera de ese plazo</h2>
      {/* Propuesta de la escuela (13/12/2026), pendiente de validar con la asesoría
          legal: ver docs/legales/PENDIENTE-REVISION.md. */}
      <p>Pasados los 10 días del derecho de arrepentimiento, podés pedir la baja escribiéndole a la escuela:</p>
      <ul>
        <li>
          <strong>Antes del inicio de la cohorte:</strong> te devolvemos lo pagado, menos el importe de la matrícula, porque
          ese lugar quedó bloqueado para vos.
        </li>
        <li>
          <strong>Después del inicio de la cohorte:</strong> lo que ya pagaste no se devuelve, y la baja cancela las cuotas que
          faltan: no tenés que pagar nada más.
        </li>
        <li>
          <strong>Si la escuela no dicta la formación o cancela tu inscripción:</strong> te devolvemos el total de lo pagado (ver el punto 6).
        </li>
      </ul>

      <h2>6. Cancelación por parte de la escuela</h2>
      <p>
        Si la escuela no puede dictar la formación o cancela una inscripción por un motivo que no depende de vos, te devuelve el total de lo pagado.
      </p>

      <h2>7. Requisitos para cursar</h2>
      <p>
        Conexión a internet, una computadora con cámara y micrófono, manejo básico de videollamadas y YouTube, y la posibilidad de asistir a
        los encuentros presenciales en San Miguel de Tucumán.
      </p>

      <h2>8. Material y grabaciones</h2>
      <p>
        El material y las grabaciones de las clases son para uso personal de cada alumna durante la formación. No se pueden distribuir ni publicar sin autorización de la escuela.
      </p>

      <h2>9. Certificación</h2>
      <p>[CONDICIONES DE APROBACIÓN Y DE ENTREGA DEL CERTIFICADO, A DEFINIR POR LA ESCUELA].</p>

      <h2>10. Datos personales</h2>
      <p>
        Tratamos tus datos según la <Link to="/privacidad">política de privacidad</Link>.
      </p>

      <h2>11. Contacto y jurisdicción</h2>
      <p>
        Consultas y reclamos: [EMAIL DE CONTACTO]. Rige la ley argentina. Para cualquier controversia son competentes los tribunales
        correspondientes al domicilio de la persona consumidora, como establece la Ley 24.240.
      </p>
    </PaginaLegal>
  );
}
