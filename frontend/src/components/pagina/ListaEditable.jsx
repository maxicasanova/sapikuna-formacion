/** Lista con agregar, quitar y reordenar. `renderItem(item, cambiar)` dibuja cada elemento. */
export default function ListaEditable({ etiqueta, items, onChange, nuevo, renderItem, maximo, textoAgregar = "+ Agregar" }) {
  function mover(i, delta) {
    const j = i + delta;
    if (j < 0 || j >= items.length) return;
    const copia = [...items];
    [copia[i], copia[j]] = [copia[j], copia[i]];
    onChange(copia);
  }

  return (
    <fieldset className="flex flex-col gap-3 border-0 p-0 m-0">
      <legend className="text-sm font-medium mb-2">{etiqueta}</legend>
      {items.map((item, i) => (
        <div key={i} className="flex flex-col gap-2 sm:flex-row sm:items-start">
          <div className="w-full sm:flex-1 min-w-0">{renderItem(item, (valor) => onChange(items.map((x, k) => (k === i ? valor : x))), i)}</div>
          <div className="flex justify-end gap-2 text-base sm:flex-col sm:gap-1 sm:text-sm">
            <button type="button" onClick={() => mover(i, -1)} disabled={i === 0} aria-label={`Subir ${etiqueta} ${i + 1}`} className="px-2 min-h-11 min-w-11 sm:min-h-[32px] sm:min-w-0 rounded border border-arena-linea disabled:opacity-40">↑</button>
            <button type="button" onClick={() => mover(i, 1)} disabled={i === items.length - 1} aria-label={`Bajar ${etiqueta} ${i + 1}`} className="px-2 min-h-11 min-w-11 sm:min-h-[32px] sm:min-w-0 rounded border border-arena-linea disabled:opacity-40">↓</button>
            <button type="button" onClick={() => onChange(items.filter((_, k) => k !== i))} aria-label={`Quitar ${etiqueta} ${i + 1}`} className="px-2 min-h-11 min-w-11 sm:min-h-[32px] sm:min-w-0 rounded border border-arena-linea text-red-700">×</button>
          </div>
        </div>
      ))}
      {(!maximo || items.length < maximo) && (
        <button type="button" onClick={() => onChange([...items, nuevo()])} className="self-start px-3 min-h-11 sm:min-h-[36px] rounded-lg border border-arena-linea text-sm">
          {textoAgregar}
        </button>
      )}
    </fieldset>
  );
}
