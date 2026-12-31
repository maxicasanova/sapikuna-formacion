import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/** Sin el permiso la ruta no existe para el usuario (el resguardo real es el 403 de la API). */
export default function RutaConPermiso({ permiso, children }) {
  const { usuario, cargando } = useAuth();
  const location = useLocation();
  if (cargando) return <p className="p-8 text-tinta-suave">Cargando…</p>;
  if (!usuario) return <Navigate to={`/ingresar?siguiente=${encodeURIComponent(location.pathname)}`} replace />;
  if (!usuario.permisos?.[permiso]) return <Navigate to="/" replace />;
  return children;
}
