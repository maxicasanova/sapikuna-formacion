import { useState } from "react";
import { Link } from "react-router-dom";
import { arrepentimientoApi } from "../api/publico";
import Campo, { CLASES_INPUT } from "../components/Campo";
import PaginaLegal from "../components/PaginaLegal";
import { ESCUELA } from "../config/sitio";
import { useAuth } from "../context/AuthContext";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { erroresPorCampo, formatoFechaHora, mensajeDeError } from "../utils/formato";

/** Botón de arrepentimiento (Res. SCI 424/2020): sin registración ni pasos extra. */
export default function Arrepentimiento() {
  const { usuario } = useAuth();
  const [datos, setDatos] = useState({
    nombre: usuario ? `${usuario.first_name} ${usuario.last_name}`.trim() : "",
    email: usuario?.email ?? "",
    documento: "",
    telefono: "",
    referencia: "",
    motivo: "",
  });
  const [enviando, setEnviando] = useState(false);
  const [errores, setErrores] = useState({});
  const [error, setError] = useState(null);
  const [resultado, setResultado] = useState(null);
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    setErrores({});
    try {
      const { data } = await arrepentimientoApi.enviar({ escuela: ESCUELA, ...datos });
      setResultado(data);
    } catch (err) {
      setErrores(erroresPorCampo(err));
      setError(mensajeDeError(err, "No pudimos registrar tu pedido. Probá de nuevo o escribinos por email."));
    } finally {
      setEnviando(false);
    }
  }

  if (resultado) {
    return (
      <PaginaLegal titulo="Recibimos tu pedido">
        <p>Registramos tu pedido de arrepentimiento el {formatoFechaHora(resultado.fecha)} (hora de Argentina).</p>
        <p className="text-lg">
          Código de identificación: <strong className="text-tinta" data-testid="codigo-arrepentimiento">{resultado.codigo}</strong>
        </p>
        <p>
          También te lo mandamos por email como constancia. La escuela se va a comunicar con vos para coordinar la devolución, sin costo para vos.
        </p>
        <Link to="/">Volver al inicio</Link>
      </PaginaLegal>
    );
  }

  return (
    <PaginaLegal titulo="Botón de arrepentimiento">
      <p>
        Dentro de los 10 días corridos desde que se confirmó tu inscripción (si el último día no es hábil, hasta el siguiente día hábil), podés revocar la inscripción sin costo y sin explicar el motivo (artículo 34 de la
        Ley 24.240 y artículo 1110 del Código Civil y Comercial). No necesitás iniciar sesión. Al enviar el formulario te damos un código de
        identificación del pedido.
      </p>
      <form onSubmit={enviar} className="mt-6 flex flex-col gap-4 not-prose" noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Nombre y apellido" error={errores.nombre}>
            <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} autoComplete="name" required />
          </Campo>
          <Campo etiqueta="Email" error={errores.email}>
            <input type="email" className={CLASES_INPUT} value={datos.email} onChange={cambiar("email")} autoComplete="email" required />
          </Campo>
          <Campo etiqueta="DNI o pasaporte" error={errores.documento}>
            <input className={CLASES_INPUT} value={datos.documento} onChange={cambiar("documento")} required />
          </Campo>
          <Campo etiqueta="Teléfono (opcional)" error={errores.telefono}>
            <input type="tel" className={CLASES_INPUT} value={datos.telefono} onChange={cambiar("telefono")} autoComplete="tel" />
          </Campo>
        </div>
        <Campo etiqueta="¿Qué contrataste?" error={errores.referencia}>
          <input
            className={CLASES_INPUT}
            value={datos.referencia}
            onChange={cambiar("referencia")}
            placeholder="Ej.: Diplomatura en Telar, cohorte abril 2027"
            required
          />
        </Campo>
        <Campo etiqueta="Comentario (opcional)" error={errores.motivo}>
          <textarea className={`${CLASES_INPUT} min-h-[96px]`} value={datos.motivo} onChange={cambiar("motivo")} />
        </Campo>
        {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
        <button type="submit" className={`${CLASES_BOTON_PRINCIPAL} self-start`} disabled={enviando}>
          {enviando ? "Enviando…" : "Enviar pedido de arrepentimiento"}
        </button>
      </form>
    </PaginaLegal>
  );
}
