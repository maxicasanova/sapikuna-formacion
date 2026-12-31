import { useState } from "react";
import { talleresEscuelaApi } from "../../../api/talleres";
import { useGuardar } from "../../../hooks/useGuardar";
import { duracionLegible } from "../../../utils/formato";
import Campo, { CLASES_INPUT } from "../../Campo";

const VACIA = { titulo: "", video: "", duracion_minutos: "", descripcion: "" };

function cuerpo(datos, orden) {
  return {
    titulo: datos.titulo,
    video: datos.video,
    descripcion: datos.descripcion,
    duracion_minutos: datos.duracion_minutos === "" ? null : Number(datos.duracion_minutos),
    ...(orden !== undefined ? { orden } : {}),
  };
}

function FormClase({ inicial, etiquetaBoton, onEnviar, onCancelar }) {
  const [datos, setDatos] = useState(inicial);
  const { enviando, errores, error, guardar } = useGuardar();
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => onEnviar(datos));
    if (respuesta && !onCancelar) setDatos(VACIA);
  }

  return (
    <form onSubmit={enviar} className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-[2fr_2fr_1fr]">
        <Campo etiqueta="Título de la clase" error={errores.titulo}>
          <input className={CLASES_INPUT} value={datos.titulo} onChange={cambiar("titulo")} required />
        </Campo>
        <Campo etiqueta="Link del video (YouTube, no listado)" error={errores.video}>
          <input className={CLASES_INPUT} value={datos.video} onChange={cambiar("video")} placeholder="https://youtu.be/…" required />
        </Campo>
        <Campo etiqueta="Minutos" error={errores.duracion_minutos}>
          <input type="number" min="1" className={CLASES_INPUT} value={datos.duracion_minutos} onChange={cambiar("duracion_minutos")} />
        </Campo>
      </div>
      <Campo etiqueta="Descripción (opcional)" error={errores.descripcion}>
        <textarea className={CLASES_INPUT} rows={2} value={datos.descripcion} onChange={cambiar("descripcion")} />
      </Campo>
      <div className="flex gap-3">
        <button type="submit" disabled={enviando} className="px-4 min-h-[40px] rounded-lg bg-cochinilla text-white font-semibold">
          {enviando ? "Guardando…" : etiquetaBoton}
        </button>
        {onCancelar && <button type="button" onClick={onCancelar} className="underline text-sm">Cancelar</button>}
      </div>
      {error && !Object.keys(errores).length && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
    </form>
  );
}

/** Clases grabadas de un taller: los videos tienen que estar en YouTube como
 * "no listado" (los privados no se pueden insertar en la plataforma). */
export default function ClasesTaller({ taller, lecciones, onCambio }) {
  const [editando, setEditando] = useState(null);
  const [borrando, setBorrando] = useState(null);
  const { error, guardar } = useGuardar();

  async function mover(i, delta) {
    // El backend renumera todas las clases juntas (0, 1, 2…) en una transacción.
    const ids = lecciones.map((l) => l.id);
    [ids[i], ids[i + delta]] = [ids[i + delta], ids[i]];
    const ok = await guardar(() => talleresEscuelaApi.reordenarLecciones(taller.id, ids));
    if (ok) onCambio();
  }

  async function borrar(id) {
    const ok = await guardar(() => talleresEscuelaApi.borrarLeccion(id));
    setBorrando(null);
    if (ok) onCambio();
  }

  return (
    <div className="flex flex-col gap-4">
      <p className="m-0 text-sm text-tinta-suave">
        En YouTube, cada video tiene que estar como <strong>no listado</strong>: los privados no se pueden ver dentro de la plataforma.
      </p>
      {lecciones.length === 0 && <p className="m-0 text-sm text-tinta-suave">Todavía no hay clases.</p>}
      <ol className="m-0 p-0 list-none flex flex-col divide-y divide-arena-borde">
        {lecciones.map((l, i) => (
          <li key={l.id} className="py-3">
            {editando === l.id ? (
              <FormClase
                inicial={{ titulo: l.titulo, video: `https://youtu.be/${l.video}`, duracion_minutos: l.duracion_minutos ?? "", descripcion: l.descripcion }}
                etiquetaBoton="Guardar"
                onEnviar={async (datos) => {
                  const r = await talleresEscuelaApi.actualizarLeccion(l.id, cuerpo(datos));
                  setEditando(null);
                  onCambio();
                  return r;
                }}
                onCancelar={() => setEditando(null)}
              />
            ) : (
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span>
                  <strong>{i + 1}. {l.titulo}</strong>
                  <span className="text-sm text-tinta-suave">
                    {l.duracion_minutos ? ` · ${duracionLegible(l.duracion_minutos)}` : ""} ·{" "}
                    <a href={`https://youtu.be/${l.video}`} target="_blank" rel="noopener noreferrer">ver en YouTube</a>
                  </span>
                </span>
                <span className="flex flex-wrap items-center gap-3 text-sm">
                  {i > 0 && <button type="button" onClick={() => mover(i, -1)} aria-label={`Subir ${l.titulo}`}>↑</button>}
                  {i < lecciones.length - 1 && <button type="button" onClick={() => mover(i, 1)} aria-label={`Bajar ${l.titulo}`}>↓</button>}
                  <button type="button" onClick={() => setEditando(l.id)} className="underline">Editar</button>
                  {borrando === l.id ? (
                    <>
                      <span>¿Borrar la clase?</span>
                      <button type="button" onClick={() => borrar(l.id)} className="text-red-700 underline">Sí, borrar</button>
                      <button type="button" onClick={() => setBorrando(null)} className="underline">No</button>
                    </>
                  ) : (
                    <button type="button" onClick={() => setBorrando(l.id)} className="text-red-700 underline" aria-label={`Borrar ${l.titulo}`}>Borrar</button>
                  )}
                </span>
              </div>
            )}
          </li>
        ))}
      </ol>
      {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
      <div className="rounded-lg border border-arena-borde p-4">
        <strong className="block mb-3">Agregar clase</strong>
        <FormClase
          inicial={VACIA}
          etiquetaBoton="Agregar clase"
          onEnviar={async (datos) => {
            // Sin orden: el backend la pone al final.
            const r = await talleresEscuelaApi.crearLeccion({ ...cuerpo(datos), taller: taller.id });
            onCambio();
            return r;
          }}
        />
      </div>
    </div>
  );
}
