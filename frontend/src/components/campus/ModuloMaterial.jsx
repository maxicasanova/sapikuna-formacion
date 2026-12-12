import { useState } from "react";
import { campusEscuelaApi } from "../../api/campus";
import { useGuardar } from "../../hooks/useGuardar";
import { formatoFecha } from "../../utils/formato";
import Campo, { CLASES_INPUT } from "../Campo";

const TIPOS = [["lectura", "Lectura"], ["video", "Video"], ["archivo", "Archivo"], ["link", "Link"]];

/** Un módulo con su material (links de Google Drive u otros). */
export default function ModuloMaterial({ modulo, materiales, onCambio }) {
  const [nuevo, setNuevo] = useState({ titulo: "", url: "", tipo: "lectura" });
  const [disponible, setDisponible] = useState(modulo.disponible_desde ?? "");
  const [confirmandoBorrado, setConfirmandoBorrado] = useState(false);
  const { enviando, errores, error, guardar } = useGuardar();

  async function agregar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => campusEscuelaApi.crearMaterial({ ...nuevo, modulo: modulo.id }));
    if (respuesta) {
      setNuevo({ titulo: "", url: "", tipo: "lectura" });
      onCambio();
    }
  }

  async function guardarDisponible() {
    const respuesta = await guardar(() => campusEscuelaApi.actualizarModulo(modulo.id, { disponible_desde: disponible || null }));
    if (respuesta) onCambio();
  }

  async function borrarMaterial(id) {
    const respuesta = await guardar(() => campusEscuelaApi.borrarMaterial(id));
    if (respuesta) onCambio();
  }

  async function borrarModulo() {
    const respuesta = await guardar(() => campusEscuelaApi.borrarModulo(modulo.id));
    if (respuesta) onCambio();
  }

  return (
    <div className="rounded-lg border border-arena-borde p-4 flex flex-col gap-3" data-testid={`modulo-${modulo.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <strong>{modulo.titulo}</strong>
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <label className="flex items-center gap-2">
            Visible desde
            <input type="date" className="min-h-[36px] px-2 border border-arena-linea rounded-lg" value={disponible} onChange={(e) => setDisponible(e.target.value)} />
          </label>
          <button type="button" onClick={guardarDisponible} disabled={enviando} className="underline text-cochinilla">Guardar</button>
          {confirmandoBorrado ? (
            <>
              <span>¿Borrar el módulo y su material?</span>
              <button type="button" onClick={borrarModulo} className="text-red-700 underline">Sí, borrar</button>
              <button type="button" onClick={() => setConfirmandoBorrado(false)} className="underline">No</button>
            </>
          ) : (
            <button type="button" onClick={() => setConfirmandoBorrado(true)} className="text-red-700 underline">Borrar módulo</button>
          )}
        </div>
      </div>
      {modulo.disponible_desde && <span className="text-xs text-tinta-suave">Las alumnas lo ven desde el {formatoFecha(modulo.disponible_desde)}.</span>}
      <ul className="m-0 p-0 list-none text-sm divide-y divide-arena-borde">
        {materiales.map((mat) => (
          <li key={mat.id} className="py-2 flex flex-wrap items-center justify-between gap-2">
            <a href={mat.url} target="_blank" rel="noopener noreferrer">{mat.titulo}</a>
            <button type="button" onClick={() => borrarMaterial(mat.id)} className="text-red-700 underline" aria-label={`Quitar ${mat.titulo}`}>Quitar</button>
          </li>
        ))}
      </ul>
      <form onSubmit={agregar} className="grid gap-3 sm:grid-cols-[1fr_1fr_auto_auto] items-end">
        <Campo etiqueta="Título del material" error={errores.titulo}>
          <input className={CLASES_INPUT} value={nuevo.titulo} onChange={(e) => setNuevo({ ...nuevo, titulo: e.target.value })} required />
        </Campo>
        <Campo etiqueta="Link (Google Drive u otro)" error={errores.url}>
          <input type="url" className={CLASES_INPUT} value={nuevo.url} onChange={(e) => setNuevo({ ...nuevo, url: e.target.value })} placeholder="https://drive.google.com/…" required />
        </Campo>
        <Campo etiqueta="Tipo">
          <select className={CLASES_INPUT} value={nuevo.tipo} onChange={(e) => setNuevo({ ...nuevo, tipo: e.target.value })}>
            {TIPOS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
          </select>
        </Campo>
        <button type="submit" disabled={enviando} className="px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">Agregar</button>
      </form>
      {error && !Object.keys(errores).length && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
    </div>
  );
}
