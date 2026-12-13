import { Link, useLocation } from "react-router-dom";
import { PAGE_CONTAINER } from "../styles/layout";
import { seccionActiva, seccionesVisibles } from "../utils/seccionesAdministracion";

/** Franja oscura arriba del encabezado, solo para el equipo de la escuela:
 * deja claro qué es administración y qué es el sitio que ven las alumnas. */
export default function BarraAdministracion({ permisos }) {
  const { pathname } = useLocation();
  const secciones = seccionesVisibles(permisos);
  if (secciones.length === 0) return null;
  return (
    <div className="bg-tinta text-white text-sm">
      <nav
        aria-label="Administración"
        className={`${PAGE_CONTAINER} py-2 flex flex-wrap items-center gap-x-5 gap-y-1`}
      >
        <span className="text-xs font-semibold uppercase tracking-wider text-white/60">Administración</span>
        {secciones.map((s) => {
          const activa = seccionActiva(s, pathname);
          return (
            <Link
              key={s.to}
              to={s.to}
              aria-current={activa ? "page" : undefined}
              className={`no-underline ${activa ? "text-white font-semibold" : "text-white/80 hover:text-white"}`}
            >
              {s.texto}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
