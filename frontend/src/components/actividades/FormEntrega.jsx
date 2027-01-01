import { useEffect, useRef, useState } from "react";
import { actividadesApi, LIMITE_ENTREGA, MAXIMO_ARCHIVOS } from "../../api/actividades";
import { useGuardar } from "../../hooks/useGuardar";
import { mensajeDeError } from "../../utils/formato";
import Campo, { CLASES_INPUT } from "../Campo";
import ArchivosEntrega from "./ArchivosEntrega";

/** Entregar una actividad: fotos o PDF (se suben al elegirlos) y un comentario.
 * Nada le llega a la escuela hasta tocar "Entregar". */
export default function FormEntrega({ actividad, onEntregada, onCancelar }) {
  const anterior = actividad.entrega;
  const [archivos, setArchivos] = useState(anterior?.archivos ?? []);
  const [comentario, setComentario] = useState(anterior?.comentario ?? "");
  const [subiendo, setSubiendo] = useState(0);
  const [erroresSubida, setErroresSubida] = useState([]);
  const entrada = useRef(null);
  const montado = useRef(true);
  const { enviando, errores, error, guardar } = useGuardar();
  const lugares = MAXIMO_ARCHIVOS - archivos.length;

  useEffect(() => {
    montado.current = true;
    return () => {
      montado.current = false;
    };
  }, []);

  async function alElegir(e) {
    const elegidos = [...(e.target.files ?? [])];
    e.target.value = "";
    const fallas = [];
    if (elegidos.length > lugares) fallas.push(`Podés sumar hasta ${MAXIMO_ARCHIVOS} archivos: los que sobraban no se subieron.`);
    const cola = elegidos.slice(0, lugares);
    setErroresSubida(fallas);
    setSubiendo(cola.length);
    // De a uno: con datos del celular, diez fotos a la vez suelen cortarse.
    for (const archivo of cola) {
      if (!montado.current) return; // canceló: no se suben los que faltan
      try {
        if (archivo.size > LIMITE_ENTREGA) throw Object.assign(new Error(), { response: { data: { detail: "pesa más de 15 MB." } } });
        const { data } = await actividadesApi.subirArchivo(archivo);
        setArchivos((actuales) => [...actuales, data]);
      } catch (err) {
        fallas.push(`${archivo.name}: ${mensajeDeError(err, "no se pudo subir. Probá de nuevo.")}`);
        setErroresSubida([...fallas]);
      } finally {
        setSubiendo((n) => n - 1);
      }
    }
  }

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() =>
      actividadesApi.entregar(actividad.id, { comentario, archivos: archivos.map((a) => a.id) })
    );
    if (respuesta) onEntregada(respuesta.data);
  }

  const vacia = !archivos.length && !comentario.trim();
  return (
    <form onSubmit={enviar} className="flex flex-col gap-4 rounded-lg bg-arena/50 p-4" aria-label={`Entregar ${actividad.titulo}`}>
      <ArchivosEntrega archivos={archivos} onQuitar={(id) => setArchivos((actuales) => actuales.filter((a) => a.id !== id))} />
      <div className="flex flex-col gap-1">
        {/* image/jpeg: el iPhone convierte solo sus fotos HEIC. */}
        <input
          ref={entrada}
          type="file"
          multiple
          accept="image/jpeg,image/png,application/pdf"
          className="hidden"
          aria-label="Fotos o PDF"
          onChange={alElegir}
        />
        <button
          type="button"
          onClick={() => entrada.current?.click()}
          disabled={subiendo > 0 || lugares <= 0}
          className="min-h-11 self-start rounded-lg border border-arena-linea bg-white px-4 font-medium disabled:opacity-60"
        >
          {subiendo > 0 ? `Subiendo… (${subiendo === 1 ? "falta 1" : `faltan ${subiendo}`})` : "+ Sumar fotos o PDF"}
        </button>
        <span className="text-xs text-tinta-suave">Hasta {MAXIMO_ARCHIVOS} archivos, JPG, PNG o PDF de 15 MB cada uno.</span>
        {erroresSubida.map((linea) => <span key={linea} role="alert" className="text-sm text-cochinilla">{linea}</span>)}
      </div>
      <Campo etiqueta="Comentario (opcional)" error={errores.comentario}>
        <textarea
          className={`${CLASES_INPUT} min-h-[88px]`}
          maxLength={3000}
          value={comentario}
          onChange={(e) => setComentario(e.target.value)}
          placeholder="Cómo te fue, qué te costó, qué querés que miremos…"
        />
      </Campo>
      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" disabled={enviando || subiendo > 0 || vacia} className="min-h-11 rounded-lg bg-cochinilla px-5 font-semibold text-white disabled:opacity-60">
          {enviando ? "Entregando…" : "Entregar"}
        </button>
        <button type="button" onClick={onCancelar} className="min-h-11 px-2 underline">Cancelar</button>
        {error && <span className="text-sm text-cochinilla" role="alert">{error}</span>}
      </div>
      <p className="m-0 text-xs text-tinta-suave">Lo que entregás lo ven solo vos y la escuela.</p>
    </form>
  );
}
