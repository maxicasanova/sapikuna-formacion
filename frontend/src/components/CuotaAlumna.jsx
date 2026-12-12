import { useEffect, useState } from "react";
import { pagosApi } from "../api/pagos";
import { formatoFecha, formatoMonto, mensajeDeError } from "../utils/formato";
import { navegarAfuera } from "../utils/navegacion";

function hoyIso() {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Argentina/Buenos_Aires" }).format(new Date());
}

/** Una línea de pago en "Mis inscripciones"; las cuotas impagas tienen botón para pagar. */
export default function CuotaAlumna({ pago, puedePagar }) {
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const impaga = pago.estado === "pendiente" || pago.estado === "rechazado";
  const vencida = impaga && pago.vencimiento && pago.vencimiento < hoyIso();

  // Al volver con "atrás" desde Mercado Pago el navegador puede restaurar la
  // página tal cual: el botón no tiene que quedar trabado en "Un momento…".
  useEffect(() => {
    const alMostrar = () => setEnviando(false);
    window.addEventListener("pageshow", alMostrar);
    return () => window.removeEventListener("pageshow", alMostrar);
  }, []);

  async function pagar() {
    setEnviando(true);
    setError(null);
    try {
      const { data } = await pagosApi.pagarCuota(pago.id);
      navegarAfuera(data.checkout_url);
    } catch (e) {
      setError(mensajeDeError(e, "No pudimos generar el link de pago. Probá de nuevo en un rato."));
      setEnviando(false);
    }
  }

  return (
    <li className="py-2 flex flex-wrap items-center justify-between gap-2">
      <span>
        {pago.concepto_display}{pago.numero_cuota ? ` ${pago.numero_cuota}` : ""} · {formatoMonto(pago.monto, pago.moneda)}
        {pago.vencimiento && <span className="text-tinta-suave"> · vence {formatoFecha(pago.vencimiento)}</span>}
      </span>
      <span className="flex items-center gap-3">
        {vencida ? (
          <span className="text-red-700 font-medium">Vencida</span>
        ) : (
          <span className="text-tinta-suave">{pago.estado_display}</span>
        )}
        {puedePagar && impaga && (
          <button
            type="button"
            onClick={pagar}
            disabled={enviando}
            className="px-3 min-h-[36px] rounded-lg bg-cochinilla text-white text-sm font-semibold disabled:opacity-60"
          >
            {enviando ? "Un momento…" : "Pagar"}
          </button>
        )}
      </span>
      {error && <span className="w-full text-sm text-cochinilla" role="alert">{error}</span>}
    </li>
  );
}
