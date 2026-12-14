/** El programa semana a semana, para la inscripta (Mi formación). Cada semana
 * se despliega por separado para que la lista no sea una pared de texto. */
export default function ProgramaSemanal({ modulos }) {
  const conSemanas = modulos.filter((m) => m.semanas?.length);
  if (!conSemanas.length) return null;
  return (
    <section className="rounded-xl border border-arena-borde bg-white p-6">
      <h2 className="font-display font-semibold text-xl m-0">Programa semana a semana</h2>
      <div className="flex flex-col gap-5 mt-3">
        {conSemanas.map((m) => (
          <div key={m.id}>
            <h3 className="font-semibold m-0">{m.titulo}</h3>
            <div className="mt-2 divide-y divide-arena-borde border-y border-arena-borde">
              {m.semanas.map((s, i) => (
                <details key={i} className="group py-1">
                  <summary className="cursor-pointer min-h-11 flex items-center gap-2 font-medium">
                    <span aria-hidden="true" className="transition-transform group-open:rotate-90">▸</span>
                    {s.titulo}
                  </summary>
                  {s.contenidos?.length > 0 && (
                    <ul className="m-0 mb-3 pl-5 space-y-1 text-tinta-media">
                      {s.contenidos.map((c, j) => <li key={j}>{c}</li>)}
                    </ul>
                  )}
                </details>
              ))}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
