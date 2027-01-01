import { Link } from "react-router-dom";
import PaginaLegal from "../components/PaginaLegal";

// BORRADOR pendiente de revisión legal (docs/legales/PENDIENTE-REVISION.md).
// Los datos entre corchetes los completa la escuela.
export default function Privacidad() {
  return (
    <PaginaLegal titulo="Política de privacidad" actualizado="[FECHA]">
      <p>
        En esta página te contamos qué datos personales recolectamos cuando te inscribís a una formación de Sapikuna — Taller &amp; Estudio
        Textil, para qué los usamos y cómo podés ejercer tus derechos, según la Ley 25.326 de Protección de los Datos Personales.
      </p>

      <h2>Quién es responsable de tus datos</h2>
      <p>
        [RAZÓN SOCIAL O NOMBRE DEL TITULAR], CUIT [CUIT], con domicilio en [DOMICILIO], San Miguel de Tucumán. Contacto: [EMAIL DE CONTACTO].
      </p>

      <h2>Qué datos recolectamos</h2>
      <ul>
        <li>Datos de tu cuenta: nombre, apellido, email y contraseña (guardada cifrada; nadie puede leerla).</li>
        <li>Datos de la inscripción: DNI o pasaporte, teléfono, país, provincia o ciudad, experiencia previa en telar y cómo nos conociste.</li>
        <li>Datos de tus pagos: plan elegido, montos, estado y número de operación de Mercado Pago. No guardamos los datos de tu tarjeta: los maneja Mercado Pago.</li>
        <li>Si pedís que te avisemos cuando abra la inscripción: nombre y email. Te escribimos una sola vez, para ese aviso; podés pedir que te demos de baja antes.</li>
        <li>Si te anotás como interesada en una residencia o especialización: nombre y email. Te escribimos una sola vez, con la fecha y los detalles; podés pedir que te demos de baja antes.</li>
        <li>Si pedís recibir información: nombre y email, para escribirte sobre nuestras formaciones (fechas, inscripción y novedades). Podés darte de baja cuando quieras respondiendo cualquiera de esos emails.</li>
        <li>Si usás el botón de arrepentimiento: nombre, email, DNI o pasaporte, teléfono (opcional) y lo que nos cuentes del pedido, para gestionarlo y dejar constancia.</li>
        <li>Si cursás la formación: las fotos, archivos y comentarios que entregás en las actividades, y la devolución de la escuela. Los ven solo vos y el equipo de la escuela.</li>
        <li>Datos técnicos mínimos para que el sitio funcione y sea seguro (por ejemplo, la dirección IP para limitar intentos de acceso).</li>
      </ul>

      <h2>Para qué los usamos</h2>
      <ul>
        <li>Gestionar tu inscripción, tu lugar en la cohorte y tus pagos.</li>
        <li>Comunicarnos con vos sobre la formación (confirmaciones, vencimientos, calendario y novedades de la cursada).</li>
        <li>Emitir comprobantes y cumplir obligaciones legales e impositivas.</li>
      </ul>
      <p>No vendemos ni cedemos tus datos para publicidad.</p>

      <h2>Con quién los compartimos</h2>
      <ul>
        <li>Mercado Pago, para procesar los pagos.</li>
        <li>Proveedores que nos prestan servicios técnicos (servidor, envío de emails), solo para ese fin y con obligación de confidencialidad.</li>
        <li>Autoridades, cuando la ley lo exija.</li>
      </ul>

      <h2>Cookies</h2>
      <p>
        Usamos solo las cookies necesarias para que inicies sesión y para proteger los formularios. No usamos cookies de publicidad ni de seguimiento. Algunas páginas muestran videos de YouTube en su modo de privacidad mejorada; al cargarlos o reproducirlos, YouTube (Google) puede recibir datos técnicos como tu dirección IP.
      </p>

      <h2>Cuánto tiempo los guardamos</h2>
      <p>
        Mientras tengas una cuenta o una inscripción activa, y después el tiempo que exijan las obligaciones legales e impositivas. [PLAZO A DEFINIR POR LA ESCUELA].
      </p>

      <h2>Tus derechos</h2>
      <p>
        Podés pedir acceso, rectificación, actualización o supresión de tus datos escribiendo a [EMAIL DE CONTACTO]. Respondemos el pedido de
        acceso dentro de los 10 días corridos y el de rectificación o supresión dentro de los 5 días hábiles, como fija la ley.
      </p>
      <p>
        El titular de los datos personales tiene la facultad de ejercer el derecho de acceso a los mismos en forma gratuita a intervalos no
        inferiores a seis meses, salvo que se acredite un interés legítimo al efecto, conforme lo establecido en el artículo 14, inciso 3 de
        la Ley N° 25.326.
      </p>
      <p>
        La Agencia de Acceso a la Información Pública, en su carácter de Órgano de Control de la Ley 25.326, tiene la atribución de atender
        las denuncias y reclamos que interpongan quienes resulten afectados en sus derechos por incumplimiento de las normas vigentes en
        materia de protección de datos personales.
      </p>

      <h2>Seguridad</h2>
      <p>
        El sitio funciona con conexión cifrada (HTTPS), las contraseñas se guardan cifradas y el acceso a los datos de las inscriptas está limitado al personal autorizado de la escuela.
      </p>

      <p>
        Ver también los <Link to="/terminos">términos de la inscripción</Link>.
      </p>
    </PaginaLegal>
  );
}
