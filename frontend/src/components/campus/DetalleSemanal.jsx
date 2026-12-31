import { useState } from "react";
import { campusEscuelaApi } from "../../api/campus";
import { useGuardar } from "../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../Campo";

const aEditable = (semanas) => (semanas ?? []).map((s) => ({ titulo: s.titulo, texto: (s.contenidos ?? []).join("\n") }));

/** El programa semana a semana de un módulo. Es know-how de la escuela: solo
 * lo ven las inscriptas confirmadas en "Mi formación", nunca la página pública. */
export default function DetalleSemanal({ modulo, onCambio }) {
  const [semanas, setSemanas] = useState(() => aEditable(modulo.semanas));
  const { enviando, error, guardado, guardar } = useGuardar();

  function cambiar(i, campo, valor) {
    setSemanas((actuales) => actuales.map((s, j) => (j === i ? { ...s, [campo]: valor } : s)));
  }

  async function enviar(e) {
    e.preventDefault();
    const cuerpo = semanas.map((s) => ({ titulo: s.titulo, contenidos: s.texto.split("\n") }));
    const respuesta = await guardar(() => campusEscuelaApi.actualizarModulo(modulo.id, { semanas: cuerpo }));
    if (respuesta) onCambio();
  }

  const cantidad = modulo.semanas?.length ?? 0;
  return (
    <details className="group rounded-lg bg-arena/50 px-4 py-2">
      <summary className="cursor-pointer min-h-11 flex items-center gap-2 text-sm font-medium">
        <span aria-hidden="true" className="transition-transform group-open:rotate-90">▸</span>
        Detalle semanal {cantidad ? `(${cantidad} ${cantidad === 1 ? "semana" : "semanas"})` : "(sin cargar)"}
      </summary>
      <form onSubmit={enviar} className="flex flex-col gap-4 py-3" aria-label={`Detalle semanal de ${modulo.titulo}`}>
        <p className="m-0 text-xs text-tinta-suave">
          Solo lo ven las inscriptas confirmadas, en Mi formación. Cada renglón de los contenidos es un ítem.
        </p>
        {semanas.map((s, i) => (
          <fieldset key={i} className="m-0 p-0 border-0 flex flex-col gap-2">
            <legend className="sr-only">Semana {i + 1}</legend>
            <Campo etiqueta={`Título de la semana ${i + 1}`}>
              <input className={CLASES_INPUT} value={s.titulo} onChange={(e) => cambiar(i, "titulo", e.target.value)} placeholder="Semana 1 · 6 hs" required />
            </Campo>
            <Campo etiqueta={`Contenidos de la semana ${i + 1}`}>
              <textarea rows={4} className={CLASES_INPUT} value={s.texto} onChange={(e) => cambiar(i, "texto", e.target.value)} />
            </Campo>
            <button type="button" onClick={() => setSemanas((actuales) => actuales.filter((_, j) => j !== i))} className="self-start min-h-11 text-sm text-red-700 underline">
              Quitar semana {i + 1}
            </button>
          </fieldset>
        ))}
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" onClick={() => setSemanas((actuales) => [...actuales, { titulo: "", texto: "" }])} className="px-4 min-h-11 rounded-lg border border-arena-linea bg-white font-medium">
            Agregar semana
          </button>
          <button type="submit" disabled={enviando} className="px-4 min-h-11 rounded-lg bg-cochinilla text-white font-semibold">
            Guardar detalle
          </button>
          {guardado && <span className="text-sm text-tinta-suave" role="status">Guardado.</span>}
        </div>
        {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
      </form>
    </details>
  );
}
