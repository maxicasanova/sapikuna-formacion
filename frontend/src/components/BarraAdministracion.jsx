import { NavLink } from "react-router-dom";
import { PAGE_CONTAINER } from "../styles/layout";

/** Secciones del panel, cada una con el permiso que la muestra. */
const SECCIONES = [
  { to: "/panel", texto: "Inscripciones", permiso: "puede_ver_inscripciones", end: true },
  { to: "/panel/talleres/solicitudes", texto: "Pedidos de talleres", permiso: "puede_ver_inscripciones" },
  // Con permiso de inscripciones, "Editar talleres" está dentro de Pedidos de talleres.
  {
    to: "/panel/talleres",
    texto: "Editar talleres",
    permiso: "puede_gestionar_talleres",
    salvo: "puede_ver_inscripciones",
    end: true,
  },
  { to: "/panel/campus", texto: "Clases y material", permiso: "puede_gestionar_campus" },
  { to: "/panel/pagina", texto: "Página principal", permiso: "puede_editar_pagina" },
  { to: "/panel/configuracion", texto: "Configuración", permiso: "puede_gestionar_oferta" },
];

export function seccionesVisibles(permisos = {}) {
  return SECCIONES.filter((s) => permisos[s.permiso] && !(s.salvo && permisos[s.salvo]));
}

/** Franja oscura arriba del encabezado, solo para el equipo de la escuela:
 * deja claro qué es administración y qué es el sitio que ven las alumnas. */
export default function BarraAdministracion({ permisos }) {
  const secciones = seccionesVisibles(permisos);
  if (secciones.length === 0) return null;
  return (
    <div className="bg-tinta text-white text-sm">
      <nav
        aria-label="Administración"
        className={`${PAGE_CONTAINER} py-2 flex flex-wrap items-center gap-x-5 gap-y-1`}
      >
        <span className="text-xs font-semibold uppercase tracking-wider text-white/60">Administración</span>
        {secciones.map((s) => (
          <NavLink
            key={s.to}
            to={s.to}
            end={s.end}
            className={({ isActive }) =>
              `no-underline ${isActive ? "text-white font-semibold" : "text-white/80 hover:text-white"}`
            }
          >
            {s.texto}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
