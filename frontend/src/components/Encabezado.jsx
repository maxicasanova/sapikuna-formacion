import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";
import Marca from "./Marca";

export default function Encabezado({ children }) {
  const { usuario, logout } = useAuth();
  return (
    <header className="border-b border-arena-borde bg-white">
      <div className={`${PAGE_CONTAINER} py-4 flex flex-wrap items-center justify-between gap-4`}>
        <Marca />
        <nav className="flex flex-wrap items-center gap-6 text-[15px]">
          {children}
          <Link to="/talleres" className="text-tinta no-underline">
            Talleres
          </Link>
          {usuario ? (
            <>
              {usuario.permisos?.puede_ver_inscripciones && (
                <Link to="/panel" className="text-tinta no-underline">
                  Panel
                </Link>
              )}
              {usuario.permisos?.puede_editar_pagina && (
                <Link to="/panel/pagina" className="text-tinta no-underline">
                  Página principal
                </Link>
              )}
              {usuario.permisos?.puede_gestionar_campus && (
                <Link to="/panel/campus" className="text-tinta no-underline">
                  Clases y material
                </Link>
              )}
              {usuario.permisos?.puede_ver_inscripciones && (
                <Link to="/panel/talleres/solicitudes" className="text-tinta no-underline">
                  Pedidos de talleres
                </Link>
              )}
              {/* Con permiso de inscripciones, "Editar talleres" está dentro de Pedidos de talleres. */}
              {usuario.permisos?.puede_gestionar_talleres && !usuario.permisos?.puede_ver_inscripciones && (
                <Link to="/panel/talleres" className="text-tinta no-underline">
                  Editar talleres
                </Link>
              )}
              {usuario.permisos?.puede_gestionar_oferta && (
                <Link to="/panel/configuracion" className="text-tinta no-underline">
                  Configuración
                </Link>
              )}
              <Link to="/mis-talleres" className="text-tinta no-underline">
                Mis talleres
              </Link>
              <Link to="/mis-inscripciones" className="text-tinta no-underline">
                Mis inscripciones
              </Link>
              <button type="button" onClick={logout} className="text-tinta-suave hover:text-tinta">
                Salir
              </button>
            </>
          ) : (
            <Link to="/ingresar" className="text-tinta no-underline">
              Iniciar sesión
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}
