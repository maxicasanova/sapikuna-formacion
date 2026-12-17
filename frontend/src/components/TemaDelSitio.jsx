import { useEffect } from "react";
import { publicoApi } from "../api/publico";
import { aplicarTema } from "../config/temas";
import { ESCUELA } from "../config/sitio";

/** Al cargar el sitio, trae el tema elegido por la escuela y lo aplica. No dibuja nada. */
export default function TemaDelSitio() {
  useEffect(() => {
    let activo = true;
    publicoApi
      .portada(ESCUELA)
      .then(({ data }) => {
        if (activo && data?.escuela?.tema) aplicarTema(data.escuela.tema);
      })
      .catch(() => {
        // Si falla, queda el último tema conocido (o el original).
      });
    return () => {
      activo = false;
    };
  }, []);
  return null;
}
