import { useEffect, useId, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { PAGE_CONTAINER } from "../styles/layout";
import { seccionActiva, seccionesVisibles } from "../utils/seccionesAdministracion";

/** Franja oscura arriba del encabezado, solo para el equipo de la escuela:
 * deja claro qué es administración y qué es el sitio que ven las alumnas.
 * En el celular es un solo renglón que se despliega: ocho links en varias
 * filas ocupaban media pantalla y eran difíciles de tocar. */
export default function BarraAdministracion({ permisos }) {
  const { pathname } = useLocation();
  const [abierta, setAbierta] = useState(false);
  const idLista = useId();
  const secciones = seccionesVisibles(permisos);

  useEffect(() => setAbierta(false), [pathname]);

  if (secciones.length === 0) return null;
  const actual = secciones.find((s) => seccionActiva(s, pathname));
  return (
    <div className="bg-tinta text-white text-sm">
      <nav
        aria-label="Administración"
        className={`${PAGE_CONTAINER} sm:py-2 sm:flex sm:flex-wrap sm:items-center sm:gap-x-5 sm:gap-y-1`}
      >
        <span className="hidden sm:inline text-xs font-semibold uppercase tracking-wider text-white/60">Administración</span>
        <button
          type="button"
          aria-expanded={abierta}
          aria-controls={idLista}
          onClick={() => setAbierta((v) => !v)}
          className="sm:hidden flex w-full min-h-12 items-center justify-between gap-3 text-left text-base"
        >
          <span className="truncate">
            <span className="text-white/70">Administración{actual ? ": " : ""}</span>
            {actual && <strong className="font-semibold">{actual.texto}</strong>}
          </span>
          <span className="shrink-0 text-white/80">
            {abierta ? "Cerrar" : "Menú"} <span aria-hidden="true">{abierta ? "▴" : "▾"}</span>
          </span>
        </button>
        <div
          id={idLista}
          className={`${abierta ? "flex" : "hidden"} flex-col pb-2 sm:flex sm:flex-row sm:flex-wrap sm:items-center sm:gap-x-5 sm:gap-y-1 sm:pb-0`}
        >
          {secciones.map((s) => {
            const activa = seccionActiva(s, pathname);
            return (
              <Link
                key={s.to}
                to={s.to}
                onClick={() => setAbierta(false)}
                aria-current={activa ? "page" : undefined}
                className={`flex min-h-12 items-center border-t border-white/15 text-base no-underline sm:inline sm:min-h-0 sm:border-0 sm:text-sm ${activa ? "text-white font-semibold" : "text-white/80 hover:text-white"}`}
              >
                {s.texto}
              </Link>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
