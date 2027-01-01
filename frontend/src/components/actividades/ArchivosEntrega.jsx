import { useEffect, useRef, useState } from "react";
import { tamanioLegible } from "../../utils/formato";

const esFoto = (a) => a.content_type.startsWith("image/");

/** Foto a pantalla completa, con anterior y siguiente. */
function Visor({ fotos, inicial, onCerrar }) {
  const [i, setI] = useState(inicial);
  const cerrar = useRef(null);
  const foto = fotos[i];

  useEffect(() => {
    const anterior = document.activeElement;
    cerrar.current?.focus();
    return () => anterior?.focus?.();
  }, []);

  useEffect(() => {
    const alTeclado = (e) => {
      if (e.key === "Escape") onCerrar();
      if (e.key === "ArrowRight") setI((n) => Math.min(n + 1, fotos.length - 1));
      if (e.key === "ArrowLeft") setI((n) => Math.max(n - 1, 0));
    };
    document.addEventListener("keydown", alTeclado);
    return () => document.removeEventListener("keydown", alTeclado);
  }, [fotos.length, onCerrar]);

  const boton = "min-h-11 min-w-11 rounded-lg bg-white/15 px-4 text-white disabled:opacity-30";
  return (
    <div role="dialog" aria-modal="true" aria-label={foto.nombre} className="fixed inset-0 z-[70] flex flex-col bg-black/90">
      <div className="flex items-center justify-between gap-3 p-3 text-sm text-white">
        <span className="truncate">{fotos.length > 1 ? `${i + 1} de ${fotos.length} · ` : ""}{foto.nombre}</span>
        <button ref={cerrar} type="button" onClick={onCerrar} className={boton}>Cerrar</button>
      </div>
      <div className="flex min-h-0 flex-1 items-center justify-center p-2" onClick={(e) => e.target === e.currentTarget && onCerrar()}>
        <img src={foto.url} alt={foto.nombre} className="max-h-full max-w-full object-contain" />
      </div>
      {fotos.length > 1 && (
        <div className="flex justify-center gap-3 p-3">
          <button type="button" onClick={() => setI(i - 1)} disabled={i === 0} className={boton}>← Anterior</button>
          <button type="button" onClick={() => setI(i + 1)} disabled={i === fotos.length - 1} className={boton}>Siguiente →</button>
        </div>
      )}
    </div>
  );
}

/** Fotos en miniatura (se agrandan al tocarlas) y PDF. Con `onQuitar`, cada uno se puede sacar. */
export default function ArchivosEntrega({ archivos, onQuitar }) {
  const [viendo, setViendo] = useState(null);
  if (!archivos.length) return null;
  const fotos = archivos.filter(esFoto);
  return (
    <>
      <ul className="m-0 grid list-none grid-cols-3 gap-2 p-0 sm:grid-cols-5">
        {archivos.map((a) => (
          <li key={a.id} className="flex min-w-0 flex-col gap-1">
            {esFoto(a) ? (
              <button type="button" onClick={() => setViendo(fotos.indexOf(a))} aria-label={`Ver ${a.nombre}`} className="aspect-square overflow-hidden rounded-lg border border-arena-borde bg-arena">
                <img src={a.url} alt="" loading="lazy" className="h-full w-full object-cover" />
              </button>
            ) : (
              <a href={a.url} target="_blank" rel="noopener noreferrer" className="flex aspect-square flex-col items-center justify-center gap-1 rounded-lg border border-arena-borde bg-arena p-2 text-center text-xs text-tinta no-underline">
                <strong>PDF</strong>
                <span className="line-clamp-2 [overflow-wrap:anywhere]">{a.nombre}</span>
                <span className="text-tinta-suave">{tamanioLegible(a.tamanio_bytes)}</span>
              </a>
            )}
            {onQuitar && (
              <button type="button" onClick={() => onQuitar(a.id)} aria-label={`Quitar ${a.nombre}`} className="min-h-11 text-sm text-red-700 underline sm:min-h-0">
                Quitar
              </button>
            )}
          </li>
        ))}
      </ul>
      {viendo !== null && <Visor fotos={fotos} inicial={viendo} onCerrar={() => setViendo(null)} />}
    </>
  );
}
