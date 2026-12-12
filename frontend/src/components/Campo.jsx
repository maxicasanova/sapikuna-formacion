export default function Campo({ etiqueta, error, children }) {
  return (
    <label className="flex flex-col gap-1.5 text-sm font-medium">
      {etiqueta}
      {children}
      {error && <span className="text-xs font-normal text-cochinilla">{error}</span>}
    </label>
  );
}

export const CLASES_INPUT =
  "w-full min-h-[44px] px-3 py-2.5 border border-arena-linea rounded-lg bg-white text-tinta font-normal focus:outline-none focus:ring-2 focus:ring-cochinilla/40";
