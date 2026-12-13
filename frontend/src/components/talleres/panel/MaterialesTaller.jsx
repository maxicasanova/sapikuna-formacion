import { useState } from "react";
import { LIMITE_MATERIAL } from "../../../api/archivos";
import { talleresEscuelaApi } from "../../../api/talleres";
import { useGuardar } from "../../../hooks/useGuardar";
import { tamanioLegible } from "../../../utils/formato";
import Campo, { CLASES_INPUT } from "../../Campo";

/** PDFs y links del taller (generales o de una clase). Solo los ven las alumnas con acceso. */
export default function MaterialesTaller({ taller, lecciones, materiales, onCambio }) {
  const [nuevo, setNuevo] = useState({ titulo: "", url: "", leccion: "" });
  const [origen, setOrigen] = useState("archivo");
  const [archivo, setArchivo] = useState(null);
  const [claveArchivo, setClaveArchivo] = useState(0);
  const { enviando, errores, error, guardar } = useGuardar();
  const nombreClase = Object.fromEntries(lecciones.map((l) => [l.id, l.titulo]));

  async function agregar(e) {
    e.preventDefault();
    const base = { taller: taller.id, titulo: nuevo.titulo, leccion: nuevo.leccion ? Number(nuevo.leccion) : null };
    const respuesta = await guardar(async () => {
      if (origen === "link") return talleresEscuelaApi.crearMaterial({ ...base, url: nuevo.url });
      if (!archivo) throw Object.assign(new Error("sin archivo"), { response: { data: { detail: "Elegí el archivo a subir." } } });
      if (archivo.size > LIMITE_MATERIAL) {
        throw Object.assign(new Error("muy grande"), { response: { data: { detail: "El archivo pesa más de 30 MB." } } });
      }
      const { data } = await talleresEscuelaApi.subirArchivo(archivo);
      return talleresEscuelaApi.crearMaterial({ ...base, archivo: data.id });
    });
    if (respuesta) {
      setNuevo({ titulo: "", url: "", leccion: "" });
      setArchivo(null);
      setClaveArchivo((k) => k + 1);
      onCambio();
    }
  }

  async function quitar(id) {
    if (await guardar(() => talleresEscuelaApi.borrarMaterial(id))) onCambio();
  }

  return (
    <div className="flex flex-col gap-3">
      {materiales.length === 0 && <p className="m-0 text-sm text-tinta-suave">Todavía no hay material.</p>}
      <ul className="m-0 p-0 list-none text-sm divide-y divide-arena-borde">
        {materiales.map((m) => (
          <li key={m.id} className="py-2 flex flex-wrap items-center justify-between gap-2">
            <span>
              <a href={m.archivo_info?.url ?? m.url} target="_blank" rel="noopener noreferrer">{m.titulo}</a>
              <span className="text-xs text-tinta-suave">
                {" · "}{m.leccion ? `Clase: ${nombreClase[m.leccion] ?? ""}` : "General"}
                {m.archivo_info ? ` · ${tamanioLegible(m.archivo_info.tamanio_bytes)}` : ""}
              </span>
            </span>
            <button type="button" onClick={() => quitar(m.id)} className="text-red-700 underline" aria-label={`Quitar ${m.titulo}`}>Quitar</button>
          </li>
        ))}
      </ul>
      <div role="radiogroup" aria-label="Cómo agregar material" className="flex gap-4 text-sm">
        <label className="flex items-center gap-2">
          <input type="radio" checked={origen === "archivo"} onChange={() => setOrigen("archivo")} /> Subir un archivo
        </label>
        <label className="flex items-center gap-2">
          <input type="radio" checked={origen === "link"} onChange={() => setOrigen("link")} /> Pegar un link
        </label>
      </div>
      <form onSubmit={agregar} className="grid gap-3 sm:grid-cols-[1fr_1fr_1fr_auto] items-end">
        <Campo etiqueta="Título" error={errores.titulo}>
          <input className={CLASES_INPUT} value={nuevo.titulo} onChange={(e) => setNuevo({ ...nuevo, titulo: e.target.value })} required />
        </Campo>
        {origen === "link" ? (
          <Campo etiqueta="Link" error={errores.url}>
            <input type="url" className={CLASES_INPUT} value={nuevo.url} onChange={(e) => setNuevo({ ...nuevo, url: e.target.value })} placeholder="https://…" required />
          </Campo>
        ) : (
          <Campo etiqueta="Archivo (PDF, JPG o PNG, hasta 30 MB)" error={errores.archivo || errores.url}>
            <input key={claveArchivo} type="file" accept="application/pdf,image/jpeg,image/png" className="text-sm min-h-[44px] py-2" onChange={(e) => setArchivo(e.target.files?.[0] ?? null)} />
          </Campo>
        )}
        <Campo etiqueta="De qué clase" error={errores.leccion}>
          <select className={CLASES_INPUT} value={nuevo.leccion} onChange={(e) => setNuevo({ ...nuevo, leccion: e.target.value })}>
            <option value="">General del taller</option>
            {lecciones.map((l) => <option key={l.id} value={l.id}>{l.titulo}</option>)}
          </select>
        </Campo>
        <button type="submit" disabled={enviando} className="px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">
          {enviando && origen === "archivo" ? "Subiendo…" : "Agregar"}
        </button>
      </form>
      {error && !Object.keys(errores).length && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
    </div>
  );
}
