import { useState } from "react";
import { Link } from "react-router-dom";
import { authApi } from "../api/auth";
import Campo, { CLASES_INPUT } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";
import { mensajeDeError } from "../utils/formato";

export default function OlvideContrasena() {
  const [email, setEmail] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [listo, setListo] = useState(null);
  const [error, setError] = useState(null);

  async function enviar(e) {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      const { data } = await authApi.olvideContrasena(email);
      setListo(data.detail);
    } catch (err) {
      setError(mensajeDeError(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-12 flex-1`}>
        <div className="max-w-sm mx-auto rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4">
          <h1 className="font-display font-bold text-2xl m-0">Olvidé mi contraseña</h1>
          {listo ? (
            <>
              <p className="m-0" role="status">{listo}</p>
              <p className="m-0 text-sm text-tinta-suave">Revisá también la carpeta de spam. El link vence en 2 horas.</p>
              <Link to="/ingresar" className="text-sm">Volver a iniciar sesión</Link>
            </>
          ) : (
            <form onSubmit={enviar} className="flex flex-col gap-4">
              <p className="m-0 text-sm text-tinta-suave">Te mandamos un link para que elijas una contraseña nueva.</p>
              <Campo etiqueta="Email">
                <input type="email" className={CLASES_INPUT} value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
              </Campo>
              {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
              <button type="submit" className={CLASES_BOTON_PRINCIPAL} disabled={enviando || !email}>
                {enviando ? "Enviando…" : "Mandame el link"}
              </button>
            </form>
          )}
        </div>
      </div>
      <PiePagina />
    </div>
  );
}
