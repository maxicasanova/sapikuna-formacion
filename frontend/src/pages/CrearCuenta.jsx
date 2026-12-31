import { useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import BotonGoogle from "../components/BotonGoogle";
import Campo, { CLASES_INPUT, REGLAS_CONTRASENA } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";
import { erroresPorCampo, mensajeDeError } from "../utils/formato";
import { destinoSeguro } from "../utils/destino";

export default function CrearCuenta() {
  const { usuario, registro } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const siguiente = params.get("siguiente");
  const destino = destinoSeguro(siguiente);
  const [datos, setDatos] = useState({ first_name: "", last_name: "", email: "", password: "" });
  const [errores, setErrores] = useState({});
  const [error, setError] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  if (usuario) return <Navigate to={destino} replace />;

  async function enviar(e) {
    e.preventDefault();
    setErrores({});
    setError(null);
    setEnviando(true);
    try {
      await registro(datos);
      navigate(destino, { replace: true });
    } catch (err) {
      const porCampo = erroresPorCampo(err);
      setErrores(porCampo);
      if (!Object.keys(porCampo).length) setError(mensajeDeError(err, "No pudimos crear tu cuenta."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-12`}>
        <form onSubmit={enviar} className="max-w-sm mx-auto rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4">
          <h1 className="font-display font-bold text-2xl m-0">Crear cuenta</h1>
          <BotonGoogle onListo={() => navigate(destino, { replace: true })} />
          <Campo etiqueta="Nombre" error={errores.first_name}>
            <input className={CLASES_INPUT} value={datos.first_name} onChange={cambiar("first_name")} autoComplete="given-name" maxLength={150} required />
          </Campo>
          <Campo etiqueta="Apellido" error={errores.last_name}>
            <input className={CLASES_INPUT} value={datos.last_name} onChange={cambiar("last_name")} autoComplete="family-name" maxLength={150} required />
          </Campo>
          <Campo etiqueta="Email" error={errores.email}>
            <input type="email" className={CLASES_INPUT} value={datos.email} onChange={cambiar("email")} autoComplete="email" required />
          </Campo>
          <Campo etiqueta="Contraseña" error={errores.password} ayuda={REGLAS_CONTRASENA}>
            <input type="password" className={CLASES_INPUT} value={datos.password} onChange={cambiar("password")} autoComplete="new-password" required />
          </Campo>
          {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
          <button type="submit" className={CLASES_BOTON_PRINCIPAL} disabled={enviando}>
            {enviando ? "Un momento…" : "Crear cuenta"}
          </button>
          <p className="m-0 text-sm text-tinta-suave">
            Usamos tus datos según la <Link to="/privacidad">política de privacidad</Link>.
          </p>
          <p className="m-0 text-sm text-tinta-suave">
            ¿Ya tenés cuenta? <Link to={`/ingresar${siguiente ? `?siguiente=${encodeURIComponent(siguiente)}` : ""}`}>Iniciá sesión</Link>.
          </p>
        </form>
      </div>
      <PiePagina />
    </div>
  );
}
