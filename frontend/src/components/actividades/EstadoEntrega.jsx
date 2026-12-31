import Badge from "../Badge";

const COLORES = { entregada: "blue", aprobada: "green", rehacer: "amber" };

export default function EstadoEntrega({ entrega }) {
  if (!entrega) return <Badge>Sin entregar</Badge>;
  return (
    <span className="flex flex-wrap gap-1.5">
      <Badge color={COLORES[entrega.estado]}>{entrega.estado_display}</Badge>
      {entrega.fuera_de_termino && <Badge color="yellow">Fuera de término</Badge>}
    </span>
  );
}
