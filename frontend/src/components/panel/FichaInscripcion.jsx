import { useState } from "react";
import { panelApi } from "../../api/panel";
import { COLOR_ESTADO } from "../../utils/estados";
import { formatoFecha, formatoFechaHora, formatoMonto, mensajeDeError } from "../../utils/formato";
import Badge from "../Badge";
import Modal, { ModalHeader } from "../Modal";

function Dato({ etiqueta, children }) {
  return (
    <div className="flex flex-col">
      <span className="text-xs text-tinta-suave">{etiqueta}</span>
      <span className="text-sm">{children || "—"}</span>
    </div>
  );
}

/** Ficha de una inscripta. Las acciones aparecen solo con puede_gestionar_inscripciones. */
export default function FichaInscripcion({ inscripcion, puedeGestionar, onCerrar, onActualizada }) {
  const [confirmandoCancelacion, setConfirmandoCancelacion] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const i = inscripcion;

  async function ejecutar(accion) {
    setEnviando(true);
    setError(null);
    try {
      const { data } = await accion(i.id);
      setConfirmandoCancelacion(false);
      onActualizada(data);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal onClose={onCerrar} size="lg" dataTestId="ficha-inscripcion">
      <ModalHeader>
        <div className="flex flex-col">
          <strong className="text-lg">{i.alumna.nombre} {i.alumna.apellido}</strong>
          <span className="text-sm text-tinta-suave">{i.alumna.email}</span>
        </div>
        <button type="button" onClick={onCerrar} aria-label="Cerrar" className="text-2xl leading-none text-tinta-suave">×</button>
      </ModalHeader>
      <div className="px-5 py-4 overflow-y-auto flex flex-col gap-5">
        <div className="flex flex-wrap items-center gap-3">
          <Badge color={COLOR_ESTADO[i.estado]}>{i.estado_display}</Badge>
          <span className="text-sm text-tinta-suave">Inscripción del {formatoFechaHora(i.created_at)}</span>
        </div>
        <div className="grid gap-4 grid-cols-2">
          <Dato etiqueta="DNI o pasaporte">{i.documento}</Dato>
          <Dato etiqueta="Teléfono">{i.telefono}</Dato>
          <Dato etiqueta="País">{i.pais}</Dato>
          <Dato etiqueta="Provincia o ciudad">{i.provincia_ciudad}</Dato>
          <Dato etiqueta="Experiencia en telar">{i.experiencia_previa_display}</Dato>
          <Dato etiqueta="Cómo nos conoció">{i.como_nos_conocio_display}</Dato>
          <Dato etiqueta="Plan">{i.plan.nombre}</Dato>
          <Dato etiqueta="Pagado">{formatoMonto(i.pagado, i.plan.moneda)}</Dato>
          {i.reserva_vence_en && i.estado === "pendiente_pago" && (
            <Dato etiqueta="Reserva hasta">{formatoFechaHora(i.reserva_vence_en)}</Dato>
          )}
          {i.cancelada_en && (
            <Dato etiqueta="Cancelada">{formatoFechaHora(i.cancelada_en)} por {i.cancelada_por}</Dato>
          )}
        </div>
        {i.pagos.length > 0 && (
          <div>
            <h3 className="text-sm font-semibold mb-2">Pagos</h3>
            <ul className="m-0 p-0 list-none text-sm divide-y divide-arena-borde">
              {i.pagos.map((p) => (
                <li key={p.id} className="py-2 flex flex-wrap justify-between gap-2">
                  <span>
                    {p.concepto_display}{p.numero_cuota ? ` ${p.numero_cuota}` : ""} · {formatoMonto(p.monto, p.moneda)}
                    {p.vencimiento && <span className="text-tinta-suave"> · vence {formatoFecha(p.vencimiento)}</span>}
                  </span>
                  <span className="text-tinta-suave">
                    {p.estado_display}{Number(p.monto_devuelto) > 0 ? ` · devuelto ${formatoMonto(p.monto_devuelto, p.moneda)}` : ""}{p.mp_payment_id ? ` · op. ${p.mp_payment_id}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
        {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
      </div>
      {puedeGestionar && i.estado !== "cancelada" && (
        <div className="px-5 py-4 border-t border-arena-borde flex flex-wrap justify-end gap-3 shrink-0">
          {confirmandoCancelacion ? (
            <>
              <span className="text-sm self-center mr-auto">
                ¿Cancelar la inscripción? Los pagos pendientes se anulan; los ya cobrados se devuelven por fuera. Le avisamos por email.
              </span>
              <button type="button" onClick={() => setConfirmandoCancelacion(false)} className="px-4 min-h-[40px] rounded-lg border border-arena-linea" disabled={enviando}>
                Volver
              </button>
              <button type="button" onClick={() => ejecutar(panelApi.cancelar)} className="px-4 min-h-[40px] rounded-lg bg-red-700 text-white" disabled={enviando}>
                Sí, cancelar
              </button>
            </>
          ) : (
            <>
              <button type="button" onClick={() => setConfirmandoCancelacion(true)} className="px-4 min-h-[40px] rounded-lg border border-arena-linea text-red-700" disabled={enviando}>
                Cancelar inscripción
              </button>
              {i.estado === "lista_espera" && (
                <button type="button" onClick={() => ejecutar(panelApi.ofrecerLugar)} className="px-4 min-h-[40px] rounded-lg bg-cochinilla text-white" disabled={enviando}>
                  Ofrecer lugar
                </button>
              )}
            </>
          )}
        </div>
      )}
    </Modal>
  );
}
