import { useState } from "react";
import { actividadesEscuelaApi } from "../../api/actividades";
import { formatoFechaHora, mensajeDeError } from "../../utils/formato";
import { CLASES_ACCION } from "../../styles/layout";
import { CLASES_INPUT } from "../Campo";
import ArchivosEntrega from "./ArchivosEntrega";
import EstadoEntrega from "./EstadoEntrega";

/** Una entrega con su devolución. El texto sin enviar (`borrador`) lo guarda la
 * página, para no perderlo al cambiar de filtro o si la lista se recarga. `onCorregida(entrega)` al guardar;
 * `onCambio()` si la alumna volvió a entregar mientras tanto. */
export default function CorregirEntrega({ entrega, borrador, onBorrador, onCorregida, onCambio }) {
  const pendiente = entrega.estado === "entregada";
  const [abierta, setAbierta] = useState(pendiente || borrador !== undefined);
  const devolucion = borrador ?? (pendiente ? "" : entrega.devolucion);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);

  async function corregir(estado) {
    if (estado === "rehacer" && !devolucion.trim()) {
      setError("Contale qué tiene que rehacer.");
      return;
    }
    setEnviando(true);
    setError(null);
    try {
      const { data } = await actividadesEscuelaApi.corregir(entrega.id, { estado, devolucion, version: entrega.entregada_en });
      onCorregida(data);
    } catch (e) {
      if (e?.response?.data?.code === "entrega_cambio") onCambio(mensajeDeError(e));
      else setError(mensajeDeError(e, "No se pudo guardar la devolución."));
      setEnviando(false);
    }
  }

  return (
    <li className="flex flex-col gap-3 rounded-xl border border-arena-borde bg-white p-4 sm:p-5" data-testid={`entrega-${entrega.id}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex flex-col">
          <strong>{entrega.alumna.nombre}</strong>
          <span className="text-sm text-tinta-suave">Entregó el {formatoFechaHora(entrega.entregada_en)}</span>
        </div>
        <EstadoEntrega entrega={entrega} />
      </div>
      {entrega.comentario && <p className="m-0 whitespace-pre-wrap text-sm [overflow-wrap:anywhere]">{entrega.comentario}</p>}
      <ArchivosEntrega archivos={entrega.archivos} />
      {entrega.devolucion && (pendiente || !abierta) && (
        <div className="rounded-lg bg-arena px-4 py-3 text-sm">
          <strong>{pendiente ? "Lo que le habías pedido" : "Tu devolución"}</strong>
          <p className="m-0 mt-1 whitespace-pre-wrap [overflow-wrap:anywhere]">{entrega.devolucion}</p>
        </div>
      )}
      {abierta ? (
        <>
          <label className="flex flex-col gap-1.5 text-sm font-medium">
            Devolución
            <textarea
              className={`${CLASES_INPUT} min-h-[96px]`}
              maxLength={3000}
              value={devolucion}
              onChange={(e) => onBorrador(e.target.value)}
              placeholder="Obligatoria si le pedís que la rehaga."
            />
          </label>
          {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
          <div className="flex flex-wrap gap-3">
            <button type="button" disabled={enviando} onClick={() => corregir("aprobada")} className="min-h-11 rounded-lg bg-cochinilla px-5 font-semibold text-white disabled:opacity-60">
              Aprobar
            </button>
            <button type="button" disabled={enviando} onClick={() => corregir("rehacer")} className="min-h-11 rounded-lg border border-arena-linea bg-white px-5 font-medium disabled:opacity-60">
              Pedir que la rehaga
            </button>
          </div>
        </>
      ) : (
        <button type="button" onClick={() => setAbierta(true)} className={`${CLASES_ACCION} self-start text-sm underline`}>Cambiar la corrección</button>
      )}
    </li>
  );
}
