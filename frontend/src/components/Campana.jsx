import { useCallback, useEffect, useId, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { notificacionesApi } from "../api/notificaciones";
import { useDesplegable } from "../hooks/useDesplegable";
import { formatoFechaHora } from "../utils/formato";

const CADA_MS = 2 * 60 * 1000;

/** Avisos dentro de la plataforma. Al abrirla se marcan como leídos los que se
 * ven; quedan resaltados hasta cerrarla. */
export default function Campana() {
  const { pathname } = useLocation();
  const { abierto, setAbierto, contenedor, boton, alSalirElFoco } = useDesplegable();
  const [datos, setDatos] = useState({ sin_leer: 0, resultados: [] });
  const [error, setError] = useState(false);
  const idPanel = useId();

  const cargar = useCallback(async () => {
    try {
      const { data } = await notificacionesApi.ultimas();
      setDatos(data);
      setError(false);
      return data;
    } catch {
      setError(true); // se muestra solo si abre la campana: no es motivo para molestar
      return null;
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar, pathname]);

  useEffect(() => {
    // Con la pestaña de fondo no se consulta; al volver, se pone al día.
    const alDia = () => document.visibilityState === "visible" && !abierto && cargar();
    const reloj = setInterval(alDia, CADA_MS);
    document.addEventListener("visibilitychange", alDia);
    return () => {
      clearInterval(reloj);
      document.removeEventListener("visibilitychange", alDia);
    };
  }, [cargar, abierto]);

  async function alternar() {
    if (abierto) {
      setAbierto(false);
      return;
    }
    setAbierto(true);
    const nuevos = await cargar();
    if (!nuevos?.sin_leer || !nuevos.resultados.length) return;
    try {
      await notificacionesApi.leer(nuevos.resultados[0].id);
      setDatos((d) => ({ ...d, sin_leer: 0 }));
    } catch {
      // Quedan sin leer: se vuelve a intentar la próxima vez que la abra.
    }
  }

  const { sin_leer: sinLeer, resultados } = datos;
  return (
    // Sin `relative`: el panel se alinea con el borde derecho del encabezado, no
    // con la campana, y así nunca se sale de la pantalla.
    <div ref={contenedor} onBlur={alSalirElFoco}>
      <button
        ref={boton}
        type="button"
        aria-label={sinLeer ? `Avisos: ${sinLeer} sin leer` : "Avisos"}
        aria-expanded={abierto}
        aria-controls={idPanel}
        onClick={alternar}
        className="relative flex h-11 w-11 items-center justify-center rounded-full text-tinta hover:bg-arena"
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9" />
          <path d="M10 20a2.2 2.2 0 0 0 4 0" />
        </svg>
        {sinLeer > 0 && (
          <span aria-hidden="true" className="absolute right-0.5 top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-cochinilla px-1 text-[11px] font-semibold text-white">
            {sinLeer > 9 ? "9+" : sinLeer}
          </span>
        )}
      </button>
      <div
        id={idPanel}
        hidden={!abierto}
        tabIndex={-1} // tocar adentro no cuenta como salir (Safari no enfoca los links)
        className="absolute right-0 sm:right-6 focus:outline-none z-20 mt-2 max-h-[70vh] w-96 max-w-[calc(100vw-3rem)] overflow-y-auto rounded-lg border border-arena-borde bg-white shadow-lg"
      >
        <p className="m-0 border-b border-arena-borde px-4 py-3 font-semibold">Avisos</p>
        {error && <p className="m-0 px-4 py-4 text-sm text-cochinilla" role="alert">No pudimos cargar los avisos.</p>}
        {!error && resultados.length === 0 && <p className="m-0 px-4 py-4 text-sm text-tinta-suave">Todavía no tenés avisos.</p>}
        <ul className="m-0 list-none divide-y divide-arena-borde p-0">
          {resultados.map((n) => (
            <li key={n.id}>
              <Link
                to={n.url}
                onClick={() => setAbierto(false)}
                className={`flex flex-col gap-0.5 px-4 py-3 text-tinta no-underline hover:bg-arena ${n.leida_en ? "" : "bg-cochinilla-suave"}`}
              >
                <span className={`text-sm ${n.leida_en ? "" : "font-semibold"}`}>
                  {n.titulo}
                  {!n.leida_en && <span className="sr-only"> (nuevo)</span>}
                </span>
                {n.texto && <span className="line-clamp-2 text-sm text-tinta-suave">{n.texto}</span>}
                <span className="text-xs text-tinta-suave">{formatoFechaHora(n.created_at)}</span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
