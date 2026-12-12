import { useEffect, useState } from "react";
import { escuelaApi } from "../../api/interesadas";
import { useGuardar } from "../../hooks/useGuardar";
import { mensajeDeError } from "../../utils/formato";
import Campo, { CLASES_INPUT } from "../Campo";
import { Pie } from "./FormCurso";
import Seccion from "./Seccion";

/** Email y WhatsApp de contacto: se usan en la página (botón de WhatsApp) y en los emails. */
export default function FormDatosEscuela() {
  const [datos, setDatos] = useState(null);
  const [errorCarga, setErrorCarga] = useState(null);
  const { enviando, errores, error, guardado, guardar } = useGuardar();

  useEffect(() => {
    escuelaApi
      .datos()
      .then(({ data }) => setDatos({ email_contacto: data.email_contacto, whatsapp: data.whatsapp }))
      .catch((e) => setErrorCarga(mensajeDeError(e)));
  }, []);

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => escuelaApi.actualizarDatos(datos));
    if (respuesta) setDatos({ email_contacto: respuesta.data.email_contacto, whatsapp: respuesta.data.whatsapp });
  }

  return (
    <Seccion titulo="Contacto de la escuela" descripcion="Se muestran en la página y al pie de los emails. Sin WhatsApp cargado, el botón no aparece.">
      {errorCarga && <p className="m-0 text-sm text-cochinilla" role="alert">{errorCarga}</p>}
      {datos && (
        <form onSubmit={enviar} className="flex flex-col gap-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Campo etiqueta="Email de contacto" error={errores.email_contacto}>
              <input type="email" className={CLASES_INPUT} value={datos.email_contacto} onChange={(e) => setDatos({ ...datos, email_contacto: e.target.value })} required />
            </Campo>
            <Campo etiqueta="WhatsApp (con código de país)" error={errores.whatsapp}>
              <input type="tel" className={CLASES_INPUT} value={datos.whatsapp} onChange={(e) => setDatos({ ...datos, whatsapp: e.target.value })} placeholder="+54 9 381 555-1234" maxLength={30} />
            </Campo>
          </div>
          <Pie enviando={enviando} error={error} guardado={guardado} />
        </form>
      )}
    </Seccion>
  );
}
