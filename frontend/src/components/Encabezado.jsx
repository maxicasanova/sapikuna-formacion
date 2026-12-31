import { Link, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useSitio } from "../context/SitioContext";
import { CLASES_TOCABLE, PAGE_CONTAINER } from "../styles/layout";
import BarraAdministracion from "./BarraAdministracion";
import Marca from "./Marca";
import MenuCuenta from "./MenuCuenta";

// Las mismas secciones en todas las páginas. Programa, modalidad y valores
// son partes de la página de la diplomatura, no ítems del menú.
const SECCIONES = [
  { texto: "Diplomatura", a: "/", activa: (p) => p === "/" || p.startsWith("/inscripcion/") },
  { texto: "La escuela", a: "/escuela", activa: (p) => p === "/escuela" },
  { texto: "Talleres", a: "/talleres", activa: (p) => p === "/talleres" || p.startsWith("/talleres/") },
];
// Solo si la escuela publicó alguna.
const RESIDENCIAS = { texto: "Residencias", a: "/residencias", activa: (p) => p === "/residencias" };

export default function Encabezado() {
  const { usuario, logout } = useAuth();
  const { pathname } = useLocation();
  const secciones = useSitio()?.hay_residencias ? [...SECCIONES, RESIDENCIAS] : SECCIONES;
  return (
    <header className="border-b border-arena-borde bg-white">
      {usuario && <BarraAdministracion permisos={usuario.permisos} />}
      <div className={`${PAGE_CONTAINER} py-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-1`}>
        <Marca />
        <nav aria-label="Sitio" className="flex flex-wrap items-center gap-x-6 text-[15px]">
          {secciones.map((s) => {
            const activa = s.activa(pathname);
            return (
              <Link
                key={s.a}
                to={s.a}
                aria-current={activa ? "page" : undefined}
                className={`${CLASES_TOCABLE} text-tinta ${activa ? "font-semibold underline decoration-cochinilla decoration-2 underline-offset-8" : "no-underline"}`}
              >
                {s.texto}
              </Link>
            );
          })}
          {usuario ? (
            <MenuCuenta usuario={usuario} onSalir={logout} />
          ) : (
            <Link to="/ingresar" className={`${CLASES_TOCABLE} text-tinta no-underline`}>
              Iniciar sesión
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}
