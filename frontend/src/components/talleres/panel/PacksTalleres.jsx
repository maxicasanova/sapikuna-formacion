import { useState } from "react";
import { talleresEscuelaApi } from "../../../api/talleres";
import { useGuardar } from "../../../hooks/useGuardar";
import { formatoMonto } from "../../../utils/formato";
import Campo, { CLASES_INPUT } from "../../Campo";

const VACIO = { nombre: "", slug: "", descripcion: "", talleres: [], precio: "", publicado: false };

function FormPack({ inicial, talleres, onEnviar, onCancelar, etiqueta }) {
  const [datos, setDatos] = useState(inicial);
  const { enviando, errores, error, guardar } = useGuardar();
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const alternar = (id) =>
    setDatos({ ...datos, talleres: datos.talleres.includes(id) ? datos.talleres.filter((t) => t !== id) : [...datos.talleres, id] });

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => onEnviar({ ...datos, precio: datos.precio === "" ? null : datos.precio }));
    if (respuesta && !onCancelar) setDatos(VACIO);
  }

  return (
    <form onSubmit={enviar} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-3">
        <Campo etiqueta="Nombre del pack" error={errores.nombre}>
          <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} required />
        </Campo>
        <Campo etiqueta="Dirección (talleres/packs/…)" error={errores.slug}>
          <input className={CLASES_INPUT} value={datos.slug} onChange={cambiar("slug")} pattern="[a-z0-9-]+" required />
        </Campo>
        <Campo etiqueta="Precio del pack en pesos" error={errores.precio}>
          <input type="number" min="0" step="0.01" className={CLASES_INPUT} value={datos.precio} onChange={cambiar("precio")} />
        </Campo>
      </div>
      <Campo etiqueta="Descripción" error={errores.descripcion}>
        <textarea className={CLASES_INPUT} rows={2} value={datos.descripcion} onChange={cambiar("descripcion")} />
      </Campo>
      <fieldset className="border-0 p-0 m-0">
        <legend className="text-sm font-medium mb-1">Talleres que incluye (al menos dos)</legend>
        <div className="flex flex-wrap gap-x-5 gap-y-2">
          {talleres.map((t) => (
            <label key={t.id} className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={datos.talleres.includes(t.id)} onChange={() => alternar(t.id)} /> {t.nombre}
            </label>
          ))}
        </div>
        {errores.talleres && <span className="text-xs text-cochinilla">{errores.talleres}</span>}
      </fieldset>
      <div className="flex flex-wrap items-center gap-4">
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={datos.publicado} onChange={cambiar("publicado")} /> Publicado
        </label>
        <button type="submit" disabled={enviando} className="px-4 min-h-[40px] rounded-lg bg-cochinilla text-white font-semibold">
          {enviando ? "Guardando…" : etiqueta}
        </button>
        {onCancelar && <button type="button" onClick={onCancelar} className="underline text-sm">Cancelar</button>}
      </div>
      {error && !Object.keys(errores).length && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
    </form>
  );
}

/** Packs: varios talleres a un precio fijo que pone la escuela. */
export default function PacksTalleres({ packs, talleres, onCambio }) {
  const [editando, setEditando] = useState(null);
  const [borrando, setBorrando] = useState(null);
  const { error, guardar } = useGuardar();
  const nombre = Object.fromEntries(talleres.map((t) => [t.id, t.nombre]));

  async function borrar(id) {
    const ok = await guardar(() => talleresEscuelaApi.borrarPack(id));
    setBorrando(null);
    if (ok) onCambio();
  }

  return (
    <div className="flex flex-col gap-4">
      <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
        {packs.map((p) => (
          <li key={p.id} className="py-3">
            {editando === p.id ? (
              <FormPack
                inicial={{ ...VACIO, ...p, precio: p.precio ?? "" }}
                talleres={talleres}
                etiqueta="Guardar"
                onEnviar={async (datos) => {
                  const r = await talleresEscuelaApi.actualizarPack(p.id, datos);
                  setEditando(null);
                  onCambio();
                  return r;
                }}
                onCancelar={() => setEditando(null)}
              />
            ) : (
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span>
                  <strong>{p.nombre}</strong> {!p.publicado && <span className="text-xs text-tinta-suave">(sin publicar)</span>}
                  <span className="block text-sm text-tinta-suave">
                    {p.talleres.map((id) => nombre[id]).join(" + ")} · {p.precio ? formatoMonto(p.precio) : "sin precio"}
                  </span>
                </span>
                <span className="flex gap-3 text-sm">
                  <button type="button" onClick={() => setEditando(p.id)} className="underline">Editar</button>
                  {borrando === p.id ? (
                    <>
                      <span>¿Borrar el pack?</span>
                      <button type="button" onClick={() => borrar(p.id)} className="text-red-700 underline">Sí, borrar</button>
                      <button type="button" onClick={() => setBorrando(null)} className="underline">No</button>
                    </>
                  ) : (
                    <button type="button" onClick={() => setBorrando(p.id)} className="text-red-700 underline" aria-label={`Borrar el pack ${p.nombre}`}>Borrar</button>
                  )}
                </span>
              </div>
            )}
          </li>
        ))}
      </ul>
      {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
      <div className="rounded-lg border border-arena-borde p-4">
        <strong className="block mb-3">Nuevo pack</strong>
        <FormPack
          inicial={VACIO}
          talleres={talleres}
          etiqueta="Crear pack"
          onEnviar={async (datos) => {
            const r = await talleresEscuelaApi.crearPack(datos);
            onCambio();
            return r;
          }}
        />
      </div>
    </div>
  );
}
