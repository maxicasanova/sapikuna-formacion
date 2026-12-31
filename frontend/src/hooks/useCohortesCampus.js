import { useEffect, useState } from "react";
import { campusEscuelaApi } from "../api/campus";
import { mensajeDeError } from "../utils/formato";

/** Cohortes del panel de clases y actividades. Arranca en la que está en curso
 * o la próxima; si no hay, en la más reciente. */
export function useCohortesCampus() {
  const [ediciones, setEdiciones] = useState([]);
  const [edicionId, setEdicionId] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let vigente = true;
    campusEscuelaApi
      .ediciones()
      .then(({ data }) => {
        if (!vigente) return;
        const hoy = new Date().toISOString().slice(0, 10);
        const abiertas = data.filter((e) => e.fecha_fin >= hoy).sort((a, b) => a.fecha_inicio.localeCompare(b.fecha_inicio));
        setEdiciones(data);
        setEdicionId((abiertas[0] ?? data[0])?.id ?? null);
      })
      .catch((e) => vigente && setError(mensajeDeError(e, "No pudimos cargar las cohortes.")));
    return () => {
      vigente = false;
    };
  }, []);

  return { ediciones, edicionId, setEdicionId, error };
}
