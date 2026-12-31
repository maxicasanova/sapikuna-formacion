import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { publicoApi } from "../api/publico";
import { ESCUELA } from "../config/sitio";
import { aplicarTema } from "../config/temas";

const SitioContext = createContext(null);
const RefrescarContext = createContext(() => {});

/** Datos de la escuela que usan todas las páginas (tema, Instagram y si hay
 * residencias publicadas). Al cargar aplica el tema elegido. */
export function SitioProvider({ children }) {
  const [sitio, setSitio] = useState(null);

  const pedido = useRef(0);

  const refrescar = useCallback(() => {
    const numero = ++pedido.current; // solo vale la respuesta del último pedido
    publicoApi
      .portada(ESCUELA)
      .then(({ data }) => {
        if (numero !== pedido.current || !data?.escuela) return;
        if (data.escuela.tema) aplicarTema(data.escuela.tema);
        setSitio(data.escuela);
      })
      .catch(() => {
        // Si falla, queda el último tema conocido y no se muestran los datos opcionales.
      });
  }, []);

  useEffect(() => {
    refrescar();
    return () => {
      pedido.current += 1;
    };
  }, [refrescar]);

  return (
    <RefrescarContext.Provider value={refrescar}>
      <SitioContext.Provider value={sitio}>{children}</SitioContext.Provider>
    </RefrescarContext.Provider>
  );
}

/** null mientras carga o si falló. */
export const useSitio = () => useContext(SitioContext);

/** Vuelve a pedir los datos: después de guardar algo que cambia el menú o el pie. */
export const useRefrescarSitio = () => useContext(RefrescarContext);
