import { useState } from "react";
import CampoTexto from "./CampoTexto";

/** Párrafos separados por una línea en blanco. Guarda el texto tal cual se tipea
 * (así el cursor no salta) y entrega la lista de párrafos. Remontarlo con `key`
 * cuando llega contenido nuevo del servidor. */
export default function CampoParrafos({ etiqueta, parrafos, onChange }) {
  const [texto, setTexto] = useState(() => parrafos.join("\n\n"));
  return (
    <CampoTexto
      etiqueta={etiqueta}
      area
      valor={texto}
      onChange={(v) => {
        setTexto(v);
        onChange(v.split(/\n\s*\n/));
      }}
    />
  );
}
