import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { talleresApi } from "../api/talleres";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import Ovillos from "../components/talleres/Ovillos";
import { CLASES_TOCABLE, PAGE_CONTAINER } from "../styles/layout";
import { duracionLegible, formatoMonto } from "../utils/formato";

function Precio({ monto, moneda }) {
  return monto ? <strong>{formatoMonto(monto, moneda)}</strong> : <span className="text-tinta-suave">Consultá el precio</span>;
}

/** Catálogo de talleres asincrónicos y packs. */
export default function Talleres() {
  const [estado, setEstado] = useState({ datos: null, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    talleresApi
      .catalogo()
      .then(({ data }) => activo && setEstado({ datos: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ datos: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, []);

  const { datos, cargando, error } = estado;

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1 flex flex-col gap-8`}>
        <div>
          <h1 className="font-display font-bold text-4xl m-0">Talleres a tu ritmo</h1>
          <p className="text-tinta-media mt-2 mb-0 max-w-2xl">
            Talleres grabados: los ves cuando quieras, las veces que necesites, y son tuyos para siempre. Cada uno es una
            técnica distinta; la dificultad va de 🧶 a 🧶🧶🧶🧶.
          </p>
        </div>

        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && <p role="alert">No pudimos cargar los talleres. Probá de nuevo en un rato.</p>}
        {datos && datos.talleres.length === 0 && <p className="text-tinta-suave">Pronto vas a ver los talleres acá.</p>}

        {datos && datos.talleres.length > 0 && (
          <ul className="m-0 p-0 list-none grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {datos.talleres.map((t) => (
              <li key={t.id} className="rounded-xl border border-arena-borde bg-white p-5 flex flex-col gap-2">
                <Ovillos nivel={t.nivel} />
                <h2 className="font-display font-semibold text-xl m-0">
                  <Link to={`/talleres/${t.slug}`} className="text-tinta no-underline hover:underline">{t.nombre}</Link>
                </h2>
                {t.bajada && <p className="m-0 text-sm text-tinta-media">{t.bajada}</p>}
                <span className="text-sm text-tinta-suave">
                  {t.cantidad_clases} {t.cantidad_clases === 1 ? "clase" : "clases"}
                  {t.duracion_total_minutos ? ` · ${duracionLegible(t.duracion_total_minutos)}` : ""}
                </span>
                <div className="mt-auto pt-2 flex items-center justify-between gap-3">
                  <Precio monto={t.precio} moneda={t.moneda} />
                  <Link to={`/talleres/${t.slug}`} className={`${CLASES_TOCABLE} text-sm font-medium`}>Ver taller →</Link>
                </div>
              </li>
            ))}
          </ul>
        )}

        {datos && datos.packs.length > 0 && (
          <section className="flex flex-col gap-4">
            <h2 className="font-display font-semibold text-2xl m-0">Packs</h2>
            <ul className="m-0 p-0 list-none grid gap-5 sm:grid-cols-2">
              {datos.packs.map((p) => (
                <li key={p.id} className="rounded-xl border border-arena-borde bg-arena p-5 flex flex-col gap-2">
                  <h3 className="font-display font-semibold text-xl m-0">
                    <Link to={`/talleres/packs/${p.slug}`} className="text-tinta no-underline hover:underline">{p.nombre}</Link>
                  </h3>
                  <span className="text-sm text-tinta-media">{p.talleres.map((t) => t.nombre).join(" + ")}</span>
                  <div className="mt-auto pt-2 flex items-center justify-between gap-3">
                    <Precio monto={p.precio} moneda={p.moneda} />
                    <Link to={`/talleres/packs/${p.slug}`} className={`${CLASES_TOCABLE} text-sm font-medium`}>Ver pack →</Link>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
