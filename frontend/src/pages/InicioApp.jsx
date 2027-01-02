import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { seccionesVisibles } from "../utils/seccionesAdministracion";

/** Por acá abre la app instalada: cada quien va directo a lo suyo, no a la portada. */
export default function InicioApp() {
  const { usuario, cargando } = useAuth();
  if (cargando) return null;
  if (!usuario) return <Navigate to="/ingresar" state={{ siguiente: "/app" }} replace />;
  const [seccion] = seccionesVisibles(usuario.permisos);
  return <Navigate to={seccion?.to ?? "/mis-inscripciones"} replace />;
}
