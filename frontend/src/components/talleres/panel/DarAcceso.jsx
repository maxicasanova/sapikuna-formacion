import { useEffect, useState } from "react";
import { accesosApi } from "../../../api/talleres";
import { useGuardar } from "../../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../../Campo";

const VACIO = { email: "", nombre: "", apellido: "", talleres: [], nota: "", solicitud: null };

/** Da acceso a uno o más talleres por email. Si la persona no tiene cuenta, se
 * crea y le llega un email para elegir su contraseña. */
export default function DarAcceso({ talleres, desdeSolicitud, onListo }) {
  const [datos, setDatos] = useState(VACIO);
  const [resultado, setResultado] = useState(null);
  const { enviando, errores, error, guardar } = useGuardar();

  useEffect(() => {
    if (!desdeSolicitud) return;
    const [nombre, ...resto] = desdeSolicitud.nombre.split(" ");
    setDatos({
      email: desdeSolicitud.email,
      nombre,
      apellido: resto.join(" "),
      talleres: desdeSolicitud.talleres,
      nota: `Pedido del ${new Date(desdeSolicitud.created_at).toLocaleDateString("es-AR")}`,
      solicitud: desdeSolicitud.id,
    });
    setResultado(null);
  }, [desdeSolicitud]);

  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });
  const alternar = (id) =>
    setDatos({ ...datos, talleres: datos.talleres.includes(id) ? datos.talleres.filter((t) => t !== id) : [...datos.talleres, id] });

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => accesosApi.dar(datos));
    if (respuesta) {
      const { email, cuenta_nueva: cuentaNueva, accesos_nuevos: nuevos } = respuesta.data;
      setResultado(
        nuevos.length === 0
          ? `${email} ya tenía acceso a esos talleres.`
          : `Listo: ${email} ya tiene acceso a ${nuevos.map((a) => a.taller.nombre).join(", ")}. ${
              cuentaNueva ? "Le mandamos un email para que elija su contraseña." : "Le avisamos por email."
            }`
      );
      setDatos(VACIO);
      onListo();
    }
  }

  return (
    <form onSubmit={enviar} className="flex flex-col gap-3" aria-label="Dar acceso">
      <div className="grid gap-3 sm:grid-cols-3">
        <Campo etiqueta="Email" error={errores.email}>
          <input type="email" className={CLASES_INPUT} value={datos.email} onChange={cambiar("email")} required />
        </Campo>
        <Campo etiqueta="Nombre (si es cuenta nueva)" error={errores.nombre}>
          <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} />
        </Campo>
        <Campo etiqueta="Apellido" error={errores.apellido}>
          <input className={CLASES_INPUT} value={datos.apellido} onChange={cambiar("apellido")} />
        </Campo>
      </div>
      <fieldset className="border-0 p-0 m-0">
        <legend className="text-sm font-medium mb-1">Talleres</legend>
        <div className="flex flex-wrap gap-x-5 gap-y-2">
          {talleres.map((t) => (
            <label key={t.id} className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={datos.talleres.includes(t.id)} onChange={() => alternar(t.id)} /> {t.nombre}
              {!t.publicado && <span className="text-xs text-tinta-suave">(sin publicar)</span>}
            </label>
          ))}
        </div>
        {errores.talleres && <span className="text-xs text-cochinilla">{errores.talleres}</span>}
      </fieldset>
      <Campo etiqueta="Nota interna (opcional; ej.: pagó por transferencia)" error={errores.nota}>
        <input className={CLASES_INPUT} value={datos.nota} maxLength={300} onChange={cambiar("nota")} />
      </Campo>
      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" disabled={enviando} className="px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">
          {enviando ? "Dando acceso…" : "Dar acceso"}
        </button>
        {datos.solicitud && (
          <span className="text-sm text-tinta-suave">
            El pedido queda marcado como atendido.{" "}
            <button type="button" onClick={() => setDatos({ ...datos, solicitud: null })} className="underline">
              No vincular al pedido
            </button>
          </span>
        )}
      </div>
      {resultado && <p className="m-0 text-sm text-green-700" role="status">{resultado}</p>}
      {error && !Object.keys(errores).length && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
    </form>
  );
}
