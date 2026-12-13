import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { talleresApi } from "../../api/talleres";
import { ESCUELA } from "../../config/sitio";
import { useAuth } from "../../context/AuthContext";
import { CLASES_BOTON_PRINCIPAL } from "../../styles/botones";
import { CLASES_CASILLA } from "../../styles/layout";
import { erroresPorCampo, mensajeDeError } from "../../utils/formato";
import { PAISES } from "../../utils/paises";
import Campo, { CLASES_INPUT } from "../Campo";

/** Pedido de un taller o pack: la escuela responde por email con el precio y
 * la forma de pago, y da el acceso cuando se acredita. */
export default function FormularioSolicitud({ taller, pack, nombreProducto }) {
  const { usuario } = useAuth();
  const [datos, setDatos] = useState({
    nombre: usuario ? `${usuario.first_name ?? ""} ${usuario.last_name ?? ""}`.trim() : "",
    email: usuario?.email ?? "",
    pais: "Argentina",
    ciudad: "",
    mensaje: "",
    acepta: false,
    sitio_web: "",
  });
  const [estado, setEstado] = useState({ enviando: false, listo: false, errores: {}, error: null });

  // La sesión puede terminar de cargar después del primer render: completa lo que siga vacío.
  useEffect(() => {
    if (!usuario) return;
    setDatos((d) => ({
      ...d,
      nombre: d.nombre || `${usuario.first_name ?? ""} ${usuario.last_name ?? ""}`.trim(),
      email: d.email || usuario.email,
    }));
  }, [usuario]);

  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function enviar(e) {
    e.preventDefault();
    setEstado({ enviando: true, listo: false, errores: {}, error: null });
    try {
      await talleresApi.solicitar(ESCUELA, { ...datos, ...(taller ? { taller } : { pack }) });
      setEstado({ enviando: false, listo: true, errores: {}, error: null });
    } catch (err) {
      const errores = erroresPorCampo(err);
      setEstado({
        enviando: false,
        listo: false,
        errores,
        error: Object.keys(errores).length ? errores.taller || errores.pack || null : mensajeDeError(err, "No pudimos enviar tu pedido. Probá de nuevo en un rato."),
      });
    }
  }

  if (estado.listo) {
    return (
      <div className="rounded-xl bg-arena p-5" role="status">
        <strong>¡Recibimos tu pedido!</strong> Te escribimos a {datos.email} con el precio y la forma de pago. Cuando se
        acredite, te damos el acceso y lo ves en "Mis talleres".
      </div>
    );
  }

  return (
    <form onSubmit={enviar} className="relative rounded-xl border border-arena-borde bg-white p-5 flex flex-col gap-3" aria-label={`Quiero ${nombreProducto}`}>
      <strong className="text-lg">Quiero {nombreProducto}</strong>
      <p className="m-0 text-sm text-tinta-suave">
        Dejanos tus datos y te escribimos con el precio y la forma de pago. Cuando se acredite, te damos el acceso.
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        <Campo etiqueta="Nombre y apellido" error={estado.errores.nombre}>
          <input className={CLASES_INPUT} value={datos.nombre} maxLength={150} onChange={cambiar("nombre")} autoComplete="name" required />
        </Campo>
        <Campo etiqueta="Email (ahí te llega el acceso)" error={estado.errores.email}>
          <input type="email" className={CLASES_INPUT} value={datos.email} onChange={cambiar("email")} autoComplete="email" required />
        </Campo>
        <Campo etiqueta="País" error={estado.errores.pais}>
          <select className={CLASES_INPUT} value={datos.pais} onChange={cambiar("pais")}>
            {PAISES.map((p) => <option key={p}>{p}</option>)}
          </select>
        </Campo>
        <Campo etiqueta="Ciudad" error={estado.errores.ciudad}>
          <input className={CLASES_INPUT} value={datos.ciudad} maxLength={120} onChange={cambiar("ciudad")} autoComplete="address-level2" />
        </Campo>
      </div>
      <Campo etiqueta="Mensaje (opcional)" error={estado.errores.mensaje}>
        <textarea className={CLASES_INPUT} rows={3} maxLength={1000} value={datos.mensaje} onChange={cambiar("mensaje")} />
      </Campo>
      {/* Campo trampa para bots: fuera de la vista y del orden de tabulación. */}
      <div aria-hidden="true" className="absolute -left-[9999px] w-px h-px overflow-hidden">
        <label>
          Sitio web
          <input tabIndex={-1} autoComplete="off" value={datos.sitio_web} onChange={cambiar("sitio_web")} />
        </label>
      </div>
      <label className="flex items-start gap-3 text-sm py-2">
        <input type="checkbox" className={CLASES_CASILLA} checked={datos.acepta} onChange={cambiar("acepta")} required />
        <span>
          Acepto que me escriban a este email por este pedido (<Link to="/privacidad">política de privacidad</Link>).
        </span>
      </label>
      {estado.errores.acepta && <span className="text-sm text-cochinilla">{estado.errores.acepta}</span>}
      {estado.error && <span className="text-sm text-cochinilla" role="alert">{estado.error}</span>}
      <button type="submit" disabled={estado.enviando} className={`${CLASES_BOTON_PRINCIPAL} self-start`}>
        {estado.enviando ? "Enviando…" : "Enviar pedido"}
      </button>
    </form>
  );
}
