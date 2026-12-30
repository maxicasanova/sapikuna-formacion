import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { authApi } from "../api/auth";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";
import { mensajeDeError } from "../utils/formato";

export default function ConfirmarEmail() {
  const { usuario, cargando, actualizar } = useAuth();
  const { hash, pathname } = useLocation();
  const token = new URLSearchParams(hash.replace(/^#/, "")).get("token");
  const [enviando, setEnviando] = useState(false);
  const [listo, setListo] = useState(null);
  const [error, setError] = useState(null);

  async function hacer(accion) {
    setEnviando(true);
    setError(null);
    try {
      const { data } = await accion();
      setListo(data.detail);
      actualizar();
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  let contenido;
  if (cargando) contenido = <p className="m-0 text-tinta-suave">Cargando…</p>;
  else if (!usuario) {
    contenido = (
      <>
        <p className="m-0">Para confirmar tu email, primero iniciá sesión con esa cuenta.</p>
        {/* Por el estado y no por ?siguiente=: el token no tiene que ir en la URL que ve el servidor. */}
        <Link to="/ingresar" state={{ siguiente: pathname + hash }} className={CLASES_BOTON_PRINCIPAL}>Iniciar sesión</Link>
      </>
    );
  } else if (listo) {
    contenido = (
      <>
        <p className="m-0" role="status">{listo}</p>
        <Link to="/">Volver al inicio</Link>
      </>
    );
  } else {
    contenido = (
      <>
        <p className="m-0">Tu cuenta: <strong>{usuario.email}</strong></p>
        {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
        {token && !error && (
          <button type="button" className={CLASES_BOTON_PRINCIPAL} disabled={enviando} onClick={() => hacer(() => authApi.confirmarEmail(token))}>
            {enviando ? "Un momento…" : "Confirmar mi email"}
          </button>
        )}
        {(!token || error) && (
          <button type="button" className={CLASES_BOTON_PRINCIPAL} disabled={enviando} onClick={() => hacer(authApi.reenviarConfirmacion)}>
            {enviando ? "Un momento…" : "Mandame un link nuevo"}
          </button>
        )}
      </>
    );
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-12 flex-1`}>
        <div className="max-w-sm mx-auto rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4">
          <h1 className="font-display font-bold text-2xl m-0">Confirmá tu email</h1>
          {contenido}
        </div>
      </div>
      <PiePagina />
    </div>
  );
}
