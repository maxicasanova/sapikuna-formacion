import { useState } from "react";
import { Link } from "react-router-dom";
import { publicoApi } from "../api/publico";
import { ESCUELA } from "../config/sitio";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { CLASES_CASILLA } from "../styles/layout";
import { erroresPorCampo, mensajeDeError } from "../utils/formato";
import Campo, { CLASES_INPUT } from "./Campo";

const textosPara = (motivo, escuela, residencia) =>
  residencia
    ? {
        acepto: `Acepto que me escriban a este email solo para contarme las novedades de ${residencia.nombre}`,
        boton: "Me interesa",
        listo: `cuando haya novedades de ${residencia.nombre}`,
      }
    : motivo === "informacion"
    ? {
        acepto: `Acepto que ${escuela} me escriba a este email con información sobre sus formaciones (fechas, inscripción y novedades). Puedo darme de baja cuando quiera`,
        boton: "Quiero recibir información",
        listo: "con información y novedades de la formación",
      }
    : {
        acepto: "Acepto que me escriban a este email solo para avisarme cuando abra la inscripción",
        boton: "Avisame",
        listo: "cuando abra la inscripción",
      };

/** Deja nombre y email en la lista de interesadas. `motivo`: "apertura"
 * (avisame cuando abra) o "informacion" (quiero recibir información).
 * Con `residencia` ({ id, nombre }) se anota en la lista de esa residencia. */
export default function FormularioInteresada({
  titulo = "Avisame cuando abra la inscripción",
  motivo = "apertura",
  sinBorde = false,
  escuela = "la escuela",
  residencia = null,
  enfocar = false,
}) {
  const textos = textosPara(motivo, escuela, residencia);
  const [datos, setDatos] = useState({ nombre: "", email: "", acepta: false, sitio_web: "" });
  const [estado, setEstado] = useState({ enviando: false, listo: false, errores: {}, error: null });

  async function enviar(e) {
    e.preventDefault();
    setEstado({ enviando: true, listo: false, errores: {}, error: null });
    try {
      await publicoApi.anotarse(ESCUELA, { ...datos, motivo, ...(residencia && { residencia: residencia.id }) });
      setEstado({ enviando: false, listo: true, errores: {}, error: null });
    } catch (err) {
      const errores = erroresPorCampo(err);
      setEstado({
        enviando: false,
        listo: false,
        errores,
        error: errores.residencia ?? (Object.keys(errores).length ? null : mensajeDeError(err, "No pudimos anotarte. Probá de nuevo en un rato.")),
      });
    }
  }

  if (estado.listo) {
    return (
      <div className="rounded-xl bg-arena p-5" role="status">
        <strong>¡Listo, {datos.nombre.split(" ")[0]}!</strong> Te vamos a escribir a {datos.email} {textos.listo}.
      </div>
    );
  }

  return (
    <form
      onSubmit={enviar}
      className={`relative flex flex-col gap-3 bg-white ${sinBorde ? "" : "rounded-xl border border-arena-borde p-5"}`}
      aria-label={titulo}
    >
      <strong>{titulo}</strong>
      <div className="grid gap-3 sm:grid-cols-2">
        <Campo etiqueta="Nombre" error={estado.errores.nombre}>
          <input className={CLASES_INPUT} value={datos.nombre} autoFocus={enfocar} maxLength={150} onChange={(e) => setDatos({ ...datos, nombre: e.target.value })} required />
        </Campo>
        <Campo etiqueta="Email" error={estado.errores.email}>
          <input type="email" className={CLASES_INPUT} value={datos.email} onChange={(e) => setDatos({ ...datos, email: e.target.value })} required />
        </Campo>
      </div>
      {/* Campo trampa para bots: fuera de la vista y del orden de tabulación. */}
      <div aria-hidden="true" className="absolute -left-[9999px] w-px h-px overflow-hidden">
        <label>
          Sitio web
          <input tabIndex={-1} autoComplete="off" value={datos.sitio_web} onChange={(e) => setDatos({ ...datos, sitio_web: e.target.value })} />
        </label>
      </div>
      <label className="flex items-start gap-3 text-sm py-2">
        <input type="checkbox" className={CLASES_CASILLA} checked={datos.acepta} onChange={(e) => setDatos({ ...datos, acepta: e.target.checked })} required />
        <span>
          {textos.acepto} (<Link to="/privacidad">política de privacidad</Link>).
        </span>
      </label>
      {estado.errores.acepta && <span className="text-sm text-cochinilla">{estado.errores.acepta}</span>}
      {estado.error && <span className="text-sm text-cochinilla" role="alert">{estado.error}</span>}
      <button type="submit" disabled={estado.enviando} className={`${CLASES_BOTON_PRINCIPAL} self-start`}>
        {estado.enviando ? "Anotando…" : textos.boton}
      </button>
    </form>
  );
}
