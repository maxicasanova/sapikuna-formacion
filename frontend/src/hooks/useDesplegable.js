import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";

/** Un botón que abre un panel: se cierra al cambiar de página, tocar afuera,
 * salir con el teclado o apretar Escape (que devuelve el foco al botón). */
export function useDesplegable() {
  const [abierto, setAbierto] = useState(false);
  const contenedor = useRef(null);
  const boton = useRef(null);
  const { pathname } = useLocation();

  useEffect(() => setAbierto(false), [pathname]);

  useEffect(() => {
    if (!abierto) return undefined;
    const alClickAfuera = (e) => {
      if (contenedor.current && !contenedor.current.contains(e.target)) setAbierto(false);
    };
    const alEscape = (e) => {
      if (e.key === "Escape") {
        setAbierto(false);
        boton.current?.focus();
      }
    };
    document.addEventListener("mousedown", alClickAfuera);
    document.addEventListener("keydown", alEscape);
    return () => {
      document.removeEventListener("mousedown", alClickAfuera);
      document.removeEventListener("keydown", alEscape);
    };
  }, [abierto]);

  const alSalirElFoco = (e) => {
    if (!contenedor.current?.contains(e.relatedTarget)) setAbierto(false);
  };

  return { abierto, setAbierto, contenedor, boton, alSalirElFoco };
}
