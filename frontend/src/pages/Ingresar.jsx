import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import BotonGoogle from "../components/BotonGoogle";
import Campo, { CLASES_INPUT } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";
import { destinoSeguro } from "../utils/destino";
import { mensajeDeError } from "../utils/formato";

export default function Ingresar() {
  const { usuario, login } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const siguiente = params.get("siguiente");
  const { state } = useLocation();
  const destino = destinoSeguro(state?.siguiente ?? siguiente);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [enviando, setEnviando] = useState(false);

  if (usuario) return <Navigate to={destino} replace />;

  async function enviar(e) {
    e.preventDefault();
    setError(null);
    setEnviando(true);
    try {
      await login(email, password);
      navigate(destino, { replace: true });
    } catch (err) {
      setError(mensajeDeError(err, "No pudimos iniciar sesión."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-12`}>
        <form onSubmit={enviar} className="max-w-sm mx-auto rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4">
          <h1 className="font-display font-bold text-2xl m-0">Iniciar sesión</h1>
          <BotonGoogle onListo={() => navigate(destino, { replace: true })} />
          <Campo etiqueta="Email">
            <input type="email" className={CLASES_INPUT} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
          </Campo>
          <Campo etiqueta="Contraseña">
            <input type="password" className={CLASES_INPUT} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          </Campo>
          <Link to="/olvide-contrasena" className="text-sm self-start">Olvidé mi contraseña</Link>
          {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
          <button type="submit" className={CLASES_BOTON_PRINCIPAL} disabled={enviando}>
            {enviando ? "Un momento…" : "Ingresar"}
          </button>
          <p className="m-0 text-sm text-tinta-suave">
            ¿Todavía no tenés cuenta? <Link to={`/crear-cuenta${siguiente ? `?siguiente=${encodeURIComponent(siguiente)}` : ""}`}>Creala acá</Link>.
          </p>
        </form>
      </div>
      <PiePagina />
    </div>
  );
}
