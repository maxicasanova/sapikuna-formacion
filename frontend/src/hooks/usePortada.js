import { useEffect, useState } from "react";
import { publicoApi } from "../api/publico";
import { ESCUELA } from "../config/sitio";

/** Cohorte destacada y textos de la página principal de la escuela.
 * `slug` es undefined mientras carga y null si no hay cohorte destacada. */
export function usePortada() {
  const [estado, setEstado] = useState({ portada: null, slug: undefined, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    publicoApi
      .portada(ESCUELA)
      .then(({ data }) => activo && setEstado({ portada: data, slug: data.edicion_destacada, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ portada: null, slug: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, []);

  return estado;
}
