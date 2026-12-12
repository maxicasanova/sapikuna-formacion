import { useEffect, useState } from "react";
import { publicoApi } from "../api/publico";

export function useEdicionPublica(slug) {
  const [estado, setEstado] = useState({ edicion: null, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    if (!slug) {
      // Sin slug todavía (esperando la portada) o sin cohorte destacada.
      setEstado({ edicion: null, cargando: slug === undefined, error: null });
      return undefined;
    }
    setEstado({ edicion: null, cargando: true, error: null });
    publicoApi
      .edicion(slug)
      .then(({ data }) => activo && setEstado({ edicion: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ edicion: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [slug]);

  return estado;
}
