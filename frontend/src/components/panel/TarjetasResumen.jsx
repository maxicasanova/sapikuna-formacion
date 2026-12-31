import { formatoMonto } from "../../utils/formato";

function Tarjeta({ etiqueta, valor }) {
  return (
    <div className="rounded-xl border border-arena-borde bg-white p-5">
      <span className="text-sm text-tinta-suave">{etiqueta}</span>
      <div className="font-display font-bold text-3xl mt-1">{valor}</div>
    </div>
  );
}

export default function TarjetasResumen({ resumen }) {
  if (!resumen) return null;
  const ocupados = resumen.cupo === null ? `${resumen.lugares_ocupados}` : `${resumen.lugares_ocupados} / ${resumen.cupo}`;
  return (
    <div className="flex flex-col gap-3">
      <div className="grid gap-4 grid-cols-2 lg:grid-cols-4">
        <Tarjeta etiqueta={resumen.cupo === null ? "Lugares ocupados (sin cupo)" : "Lugares ocupados"} valor={ocupados} />
        <Tarjeta etiqueta="Pago confirmado" valor={resumen.confirmadas} />
        <Tarjeta etiqueta="Pago pendiente" valor={resumen.pendientes} />
        <Tarjeta etiqueta="Lista de espera" valor={resumen.lista_espera} />
      </div>
      {resumen.cuotas_vencidas > 0 && (
        <p className="m-0 text-sm text-red-700">
          {resumen.cuotas_vencidas === 1 ? "1 cuota vencida sin pagar" : `${resumen.cuotas_vencidas} cuotas vencidas sin pagar`}
        </p>
      )}
      {resumen.recaudado.length > 0 && (
        <p className="m-0 text-sm text-tinta-suave">
          Recaudado: {resumen.recaudado.map((r) => formatoMonto(r.total, r.moneda)).join(" · ")}
        </p>
      )}
    </div>
  );
}
