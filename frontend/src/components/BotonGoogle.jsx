import { useEffect, useRef, useState } from "react";
import { authApi } from "../api/auth";
import { useAuth } from "../context/AuthContext";
import { mensajeDeError } from "../utils/formato";

const SCRIPT_GOOGLE = "https://accounts.google.com/gsi/client";

/** Carga el script de Google Identity Services una sola vez y solo donde hay botón. */
function cargarScript() {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (!cargarScript.promesa) {
    cargarScript.promesa = new Promise((resolver, rechazar) => {
      const script = document.createElement("script");
      script.src = SCRIPT_GOOGLE;
      script.async = true;
      script.onload = resolver;
      script.onerror = () => {
        cargarScript.promesa = null;
        rechazar(new Error("No se pudo cargar Google"));
      };
      document.head.appendChild(script);
    });
  }
  return cargarScript.promesa;
}

/** "Continuar con Google". Google le da al navegador un ID token y el backend
 * lo verifica; si el backend no tiene GOOGLE_CLIENT_ID, el botón no aparece. */
export default function BotonGoogle({ onListo }) {
  const { loginConGoogle } = useAuth();
  const contenedor = useRef(null);
  const [config, setConfig] = useState(null);
  const [error, setError] = useState(null);
  const [enviando, setEnviando] = useState(false);
  // El callback de Google se registra una vez: siempre lee la versión actual.
  const alVolver = useRef(null);
  alVolver.current = async ({ credential }) => {
    setError(null);
    setEnviando(true);
    try {
      await loginConGoogle(credential);
      onListo?.();
    } catch (err) {
      setError(mensajeDeError(err, "No pudimos iniciar sesión con Google."));
    } finally {
      setEnviando(false);
    }
  };

  useEffect(() => {
    let activo = true;
    authApi
      .googleConfig()
      .then(({ data }) => activo && setConfig(data))
      .catch(() => activo && setConfig({ habilitado: false }));
    return () => {
      activo = false;
    };
  }, []);

  useEffect(() => {
    if (!config?.habilitado) return undefined;
    let activo = true;
    cargarScript()
      .then(() => {
        if (!activo || !contenedor.current) return;
        window.google.accounts.id.initialize({
          client_id: config.client_id,
          callback: (respuesta) => alVolver.current(respuesta),
          auto_select: false,
          cancel_on_tap_outside: true,
        });
        window.google.accounts.id.renderButton(contenedor.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          text: "continue_with",
          shape: "rectangular",
          locale: "es",
          // Google acepta como mucho 400 px.
          width: Math.min(contenedor.current.offsetWidth || 320, 400),
        });
      })
      .catch(() => activo && setError("No pudimos cargar el botón de Google. Probá de nuevo en un rato."));
    return () => {
      activo = false;
    };
  }, [config]);

  if (!config?.habilitado) return null;

  return (
    <div className="flex flex-col gap-2">
      <div ref={contenedor} className="min-h-[44px]" aria-busy={enviando} data-testid="boton-google" />
      {enviando && <p className="m-0 text-sm text-tinta-suave" role="status">Entrando…</p>}
      {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
      <div className="flex items-center gap-3 text-sm text-tinta-suave" aria-hidden="true">
        <span className="flex-1 border-t border-arena-borde" />o con tu email<span className="flex-1 border-t border-arena-borde" />
      </div>
    </div>
  );
}
