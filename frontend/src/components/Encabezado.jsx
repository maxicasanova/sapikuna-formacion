import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";
import BarraAdministracion from "./BarraAdministracion";
import Marca from "./Marca";
import MenuCuenta from "./MenuCuenta";

export default function Encabezado({ children }) {
  const { usuario, logout } = useAuth();
  return (
    <header className="border-b border-arena-borde bg-white">
      {usuario && <BarraAdministracion permisos={usuario.permisos} />}
      <div className={`${PAGE_CONTAINER} py-4 flex flex-wrap items-center justify-between gap-4`}>
        <Marca />
        <nav aria-label="Sitio" className="flex flex-wrap items-center gap-6 text-[15px]">
          {children}
          <Link to="/escuela" className="text-tinta no-underline">
            La escuela
          </Link>
          <Link to="/talleres" className="text-tinta no-underline">
            Talleres
          </Link>
          {usuario ? (
            <MenuCuenta usuario={usuario} onSalir={logout} />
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
