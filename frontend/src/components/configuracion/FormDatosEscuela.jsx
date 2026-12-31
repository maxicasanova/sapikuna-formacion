import { useEffect, useState } from "react";
import { escuelaApi } from "../../api/interesadas";
import { useRefrescarSitio } from "../../context/SitioContext";
import { useGuardar } from "../../hooks/useGuardar";
import { mensajeDeError } from "../../utils/formato";
import Campo, { CLASES_INPUT } from "../Campo";
import { Pie } from "./FormCurso";
import Seccion from "./Seccion";

const CAMPOS = ["email_contacto", "whatsapp", "instagram_formacion", "instagram_taller"];
const elegir = (data) => Object.fromEntries(CAMPOS.map((c) => [c, data[c] ?? ""]));

/** Email, WhatsApp e Instagram de contacto: se usan en la página (botón de WhatsApp) y en los emails. */
export default function FormDatosEscuela() {
  const [datos, setDatos] = useState(null);
  const [errorCarga, setErrorCarga] = useState(null);
  const refrescarSitio = useRefrescarSitio();
  const { enviando, errores, error, guardado, guardar } = useGuardar();

  useEffect(() => {
    escuelaApi
      .datos()
      .then(({ data }) => setDatos(elegir(data)))
      .catch((e) => setErrorCarga(mensajeDeError(e)));
  }, []);

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => escuelaApi.actualizarDatos(datos));
    if (respuesta) {
      setDatos(elegir(respuesta.data));
      refrescarSitio();
    }
  }

  return (
    <Seccion titulo="Contacto de la escuela" descripcion="Se muestran en la página; el email y el WhatsApp, también al pie de los emails. Lo que dejes vacío no aparece.">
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
            <Campo etiqueta="Instagram de la formación" error={errores.instagram_formacion}>
              <input className={CLASES_INPUT} value={datos.instagram_formacion} onChange={(e) => setDatos({ ...datos, instagram_formacion: e.target.value })} placeholder="@usuario" maxLength={200} />
            </Campo>
            <Campo etiqueta="Instagram del taller" error={errores.instagram_taller}>
              <input className={CLASES_INPUT} value={datos.instagram_taller} onChange={(e) => setDatos({ ...datos, instagram_taller: e.target.value })} placeholder="@usuario" maxLength={200} />
            </Campo>
          </div>
          <Pie enviando={enviando} error={error} guardado={guardado} />
        </form>
      )}
    </Seccion>
  );
}
