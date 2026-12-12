export default function Seccion({ titulo, descripcion, children, acciones }) {
  return (
    <section className="rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-display font-semibold text-xl m-0">{titulo}</h2>
          {descripcion && <p className="m-0 mt-1 text-sm text-tinta-suave">{descripcion}</p>}
        </div>
        {acciones}
      </div>
      {children}
    </section>
  );
}
