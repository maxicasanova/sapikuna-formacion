import { createContext, useContext, useEffect, useState } from "react";
import { publicoApi } from "../api/publico";
import { ESCUELA } from "../config/sitio";
import { aplicarTema } from "../config/temas";

const SitioContext = createContext(null);

/** Datos de la escuela que usan todas las páginas (tema, Instagram y si hay
 * residencias publicadas). Al cargar aplica el tema elegido. */
export function SitioProvider({ children }) {
  const [sitio, setSitio] = useState(null);

  useEffect(() => {
    let activo = true;
    publicoApi
      .portada(ESCUELA)
      .then(({ data }) => {
        if (!activo || !data?.escuela) return;
        if (data.escuela.tema) aplicarTema(data.escuela.tema);
        setSitio(data.escuela);
      })
      .catch(() => {
        // Si falla, queda el último tema conocido y no se muestran los datos opcionales.
      });
    return () => {
      activo = false;
    };
  }, []);

  return <SitioContext.Provider value={sitio}>{children}</SitioContext.Provider>;
}

/** null mientras carga o si falló. */
export const useSitio = () => useContext(SitioContext);
