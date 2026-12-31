import { useState } from "react";
import { archivosApi, LIMITE_MATERIAL } from "../../api/archivos";
import { campusEscuelaApi } from "../../api/campus";
import { useGuardar } from "../../hooks/useGuardar";
import { formatoFecha, tamanioLegible } from "../../utils/formato";
import { CLASES_ACCION } from "../../styles/layout";
import Campo, { CLASES_INPUT } from "../Campo";
import DetalleSemanal from "./DetalleSemanal";

const TIPOS = [["lectura", "Lectura"], ["video", "Video"], ["archivo", "Archivo"], ["link", "Link"]];

/** Un módulo con su material: archivos subidos a la plataforma (solo los ven
 * las inscriptas confirmadas) o links de Google Drive u otros. */
export default function ModuloMaterial({ modulo, materiales, onCambio }) {
  const [nuevo, setNuevo] = useState({ titulo: "", url: "", tipo: "lectura" });
  const [origen, setOrigen] = useState("archivo"); // "archivo" | "link"
  const [archivo, setArchivo] = useState(null);
  const [claveArchivo, setClaveArchivo] = useState(0); // para vaciar el input de archivo
  const [disponible, setDisponible] = useState(modulo.disponible_desde ?? "");
  const [confirmandoBorrado, setConfirmandoBorrado] = useState(false);
  const { enviando, errores, error, guardar } = useGuardar();

  async function agregar(e) {
    e.preventDefault();
    const respuesta = await guardar(async () => {
      if (origen === "link") return campusEscuelaApi.crearMaterial({ ...nuevo, modulo: modulo.id });
      if (!archivo) {
        throw Object.assign(new Error("sin archivo"), { response: { data: { detail: "Elegí el archivo a subir." } } });
      }
      if (archivo.size > LIMITE_MATERIAL) {
        throw Object.assign(new Error("archivo muy grande"), {
          response: { data: { detail: "El archivo pesa más de 30 MB. Para algo más pesado, usá un link." } },
        });
      }
      const { data } = await archivosApi.subirMaterial(archivo);
      return campusEscuelaApi.crearMaterial({ titulo: nuevo.titulo, tipo: nuevo.tipo, archivo: data.id, modulo: modulo.id });
    });
    if (respuesta) {
      setNuevo({ titulo: "", url: "", tipo: "lectura" });
      setArchivo(null);
      setClaveArchivo((k) => k + 1);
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
    <div className="rounded-lg border border-arena-borde p-3 sm:p-4 flex flex-col gap-3" data-testid={`modulo-${modulo.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <strong>{modulo.titulo}</strong>
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <label className="flex items-center gap-2">
            Visible desde
            <input type="date" className="min-h-11 sm:min-h-[36px] px-2 border border-arena-linea rounded-lg" value={disponible} onChange={(e) => setDisponible(e.target.value)} />
          </label>
          <button type="button" onClick={guardarDisponible} disabled={enviando} className={`${CLASES_ACCION} underline text-cochinilla`}>Guardar</button>
          {confirmandoBorrado ? (
            <>
              <span>¿Borrar el módulo, su material y sus actividades?</span>
              <button type="button" onClick={borrarModulo} className={`${CLASES_ACCION} text-red-700 underline`}>Sí, borrar</button>
              <button type="button" onClick={() => setConfirmandoBorrado(false)} className={`${CLASES_ACCION} px-2 underline`}>No</button>
            </>
          ) : (
            <button type="button" onClick={() => setConfirmandoBorrado(true)} className={`${CLASES_ACCION} text-red-700 underline`}>Borrar módulo</button>
          )}
        </div>
      </div>
      {modulo.disponible_desde && <span className="text-xs text-tinta-suave">Las alumnas ven el material desde el {formatoFecha(modulo.disponible_desde)}.</span>}
      <DetalleSemanal modulo={modulo} onCambio={onCambio} />
      <ul className="m-0 p-0 list-none text-sm divide-y divide-arena-borde">
        {materiales.map((mat) => (
          <li key={mat.id} className="py-2 flex flex-wrap items-center justify-between gap-2">
            <span>
              <a href={mat.archivo_info?.url ?? mat.url} target="_blank" rel="noopener noreferrer">{mat.titulo}</a>
              {mat.archivo_info && (
                <span className="text-xs text-tinta-suave"> · {mat.archivo_info.nombre} · {tamanioLegible(mat.archivo_info.tamanio_bytes)}</span>
              )}
            </span>
            <button type="button" onClick={() => borrarMaterial(mat.id)} className={`${CLASES_ACCION} text-red-700 underline`} aria-label={`Quitar ${mat.titulo}`}>Quitar</button>
          </li>
        ))}
      </ul>
      <div role="radiogroup" aria-label={`Cómo agregar material a ${modulo.titulo}`} className="flex flex-wrap gap-x-4 text-sm">
        <label className="flex min-h-11 sm:min-h-0 items-center gap-2">
          <input type="radio" checked={origen === "archivo"} onChange={() => setOrigen("archivo")} /> Subir un archivo
        </label>
        <label className="flex min-h-11 sm:min-h-0 items-center gap-2">
          <input type="radio" checked={origen === "link"} onChange={() => setOrigen("link")} /> Pegar un link
        </label>
      </div>
      <form onSubmit={agregar} className="grid grid-cols-1 gap-3 sm:grid-cols-[1fr_1fr_auto_auto] items-end">
        <Campo etiqueta="Título del material" error={errores.titulo}>
          <input className={CLASES_INPUT} value={nuevo.titulo} onChange={(e) => setNuevo({ ...nuevo, titulo: e.target.value })} required />
        </Campo>
        {origen === "link" ? (
          <Campo etiqueta="Link (Google Drive u otro)" error={errores.url}>
            <input type="url" className={CLASES_INPUT} value={nuevo.url} onChange={(e) => setNuevo({ ...nuevo, url: e.target.value })} placeholder="https://drive.google.com/…" required />
          </Campo>
        ) : (
          <Campo etiqueta="Archivo (PDF, JPG o PNG, hasta 30 MB)" error={errores.archivo}>
            <input
              key={claveArchivo}
              type="file"
              accept="application/pdf,image/jpeg,image/png"
              className="w-full min-w-0 text-sm min-h-[44px] py-2"
              onChange={(e) => setArchivo(e.target.files?.[0] ?? null)}
            />
          </Campo>
        )}
        <Campo etiqueta="Tipo">
          <select className={CLASES_INPUT} value={nuevo.tipo} onChange={(e) => setNuevo({ ...nuevo, tipo: e.target.value })}>
            {TIPOS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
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
