// Patrón único de badge de estado para todo el frontend (ver CLAUDE.md,
// convenciones visuales / auditoría ADC-74): bg-{color}-50 text-{color}-700
// border-{color}-200. "gray" es la única excepción (bg-100) — a diferencia
// de un badge de color, necesita contraste propio contra un fondo blanco de
// página/tarjeta, donde gray-50 casi no se distingue.
const COLOR_CLASSES = {
  gray: "bg-gray-100 text-gray-600 border-gray-200",
  green: "bg-green-50 text-green-700 border-green-200",
  yellow: "bg-yellow-50 text-yellow-700 border-yellow-200",
  red: "bg-red-50 text-red-700 border-red-200",
  blue: "bg-blue-50 text-blue-700 border-blue-200",
  indigo: "bg-indigo-50 text-indigo-700 border-indigo-200",
  purple: "bg-purple-50 text-purple-700 border-purple-200",
  amber: "bg-amber-50 text-amber-700 border-amber-200",
};

// "md" cubre la inmensa mayoría de los badges de estado (fila/card de
// listado, header de detalle). "sm" es para contextos densos donde varios
// badges conviven en una sola línea junto a otro texto chico (ej. tags de
// asistente en DetalleSlot).
const SIZE_CLASSES = {
  md: "text-xs px-2 py-0.5 rounded-md",
  sm: "text-[10px] px-1.5 py-0.5 rounded",
};

export default function Badge({ color = "gray", size = "md", className = "", children }) {
  const colorCls = COLOR_CLASSES[color] ?? COLOR_CLASSES.gray;
  const sizeCls = SIZE_CLASSES[size] ?? SIZE_CLASSES.md;
  return (
    <span className={`inline-block font-medium border ${sizeCls} ${colorCls}${className ? ` ${className}` : ""}`}>
      {children}
    </span>
  );
}
