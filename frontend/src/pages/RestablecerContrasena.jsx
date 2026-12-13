import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { authApi } from "../api/auth";
import Campo, { CLASES_INPUT, REGLAS_CONTRASENA } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";
import { erroresPorCampo, mensajeDeError } from "../utils/formato";

export default function RestablecerContrasena() {
  // El token viene en el fragmento (#uid=…&token=…): el navegador no lo manda
  // al servidor, así no queda en logs ni en el Referer.
  const { hash } = useLocation();
  const params = new URLSearchParams(hash.replace(/^#/, ""));
  const uid = params.get("uid");
  const token = params.get("token");
  const [password, setPassword] = useState("");
  const [repetida, setRepetida] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [listo, setListo] = useState(false);
  const [error, setError] = useState(null);
  const [errorCampo, setErrorCampo] = useState(null);

  async function enviar(e) {
    e.preventDefault();
    setError(null);
    setErrorCampo(null);
    if (password !== repetida) {
      setErrorCampo("Las dos contraseñas no coinciden.");
      return;
    }
    setEnviando(true);
    try {
      await authApi.restablecerContrasena({ uid, token, password });
      setListo(true);
    } catch (err) {
      setErrorCampo(erroresPorCampo(err).password ?? null);
      setError(err?.response?.data?.code === "link_invalido" ? "link_invalido" : mensajeDeError(err));
    } finally {
      setEnviando(false);
    }
  }

  let contenido;
  if (!uid || !token) {
    contenido = (
      <p className="m-0">Este link no es válido. <Link to="/olvide-contrasena">Pedí uno nuevo</Link>.</p>
    );
  } else if (listo) {
    contenido = (
      <>
        <p className="m-0" role="status">Listo, ya cambiaste tu contraseña.</p>
        <Link to="/ingresar" className={CLASES_BOTON_PRINCIPAL}>Iniciar sesión</Link>
      </>
    );
  } else {
    contenido = (
      <form onSubmit={enviar} className="flex flex-col gap-4">
        <Campo etiqueta="Contraseña nueva" error={errorCampo} ayuda={REGLAS_CONTRASENA}>
          <input type="password" className={CLASES_INPUT} value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required />
        </Campo>
        <Campo etiqueta="Repetila">
          <input type="password" className={CLASES_INPUT} value={repetida} onChange={(e) => setRepetida(e.target.value)} autoComplete="new-password" required />
        </Campo>
        {error === "link_invalido" ? (
          <p className="m-0 text-sm text-cochinilla" role="alert">
            El link venció o ya se usó. <Link to="/olvide-contrasena">Pedí uno nuevo</Link>.
          </p>
        ) : (
          error && !errorCampo && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>
        )}
        <button type="submit" className={CLASES_BOTON_PRINCIPAL} disabled={enviando}>
          {enviando ? "Guardando…" : "Guardar contraseña"}
        </button>
      </form>
    );
  }

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-12 flex-1`}>
        <div className="max-w-sm mx-auto rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4">
          <h1 className="font-display font-bold text-2xl m-0">Elegí una contraseña nueva</h1>
          {contenido}
        </div>
      </div>
      <PiePagina />
    </div>
  );
}
