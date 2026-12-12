import { useState } from "react";
import { erroresPorCampo, mensajeDeError } from "../utils/formato";

/** Estado de un formulario que guarda contra la API: enviando, errores y aviso de guardado. */
export function useGuardar() {
  const [enviando, setEnviando] = useState(false);
  const [errores, setErrores] = useState({});
  const [error, setError] = useState(null);
  const [guardado, setGuardado] = useState(false);

  async function guardar(accion) {
    setEnviando(true);
    setErrores({});
    setError(null);
    setGuardado(false);
    try {
      const resultado = await accion();
      setGuardado(true);
      return resultado;
    } catch (e) {
      setErrores(erroresPorCampo(e));
      setError(mensajeDeError(e, "No se pudo guardar."));
      return null;
    } finally {
      setEnviando(false);
    }
  }

  return { enviando, errores, error, guardado, guardar, setGuardado };
}
