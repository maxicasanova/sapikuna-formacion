import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { talleresApi } from "../api/talleres";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import FormularioSolicitud from "../components/talleres/FormularioSolicitud";
import Ovillos from "../components/talleres/Ovillos";
import { PAGE_CONTAINER } from "../styles/layout";
import { formatoMonto } from "../utils/formato";

/** Página pública de un pack: qué talleres trae y cuánto se ahorra (lo calcula el backend). */
export default function PackTalleres() {
  const { slug } = useParams();
  const [estado, setEstado] = useState({ pack: null, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    talleresApi
      .pack(slug)
      .then(({ data }) => activo && setEstado({ pack: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ pack: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [slug]);

  const { pack: p, cargando, error } = estado;
  const ahorro = p?.precio && p?.precio_por_separado && Number(p.precio_por_separado) > Number(p.precio);

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1 flex flex-col gap-6`}>
        <Link to="/talleres" className="text-sm">← Todos los talleres</Link>
        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && (
          <p role="alert">
            {error?.response?.status === 404 ? "No encontramos ese pack." : "No pudimos cargar el pack. Probá de nuevo en un rato."}
          </p>
        )}
        {p && (
          <div className="flex flex-wrap gap-8 items-start">
            <div className="flex-[1_1_520px] min-w-0 flex flex-col gap-5">
              <div>
                <span className="text-sm font-semibold text-cochinilla">PACK</span>
                <h1 className="font-display font-bold text-4xl m-0">{p.nombre}</h1>
              </div>
              {p.descripcion && <p className="m-0 whitespace-pre-line">{p.descripcion}</p>}
              <section className="rounded-xl border border-arena-borde bg-white p-5">
                <h2 className="font-display font-semibold text-xl m-0">Incluye</h2>
                <ul className="m-0 mt-3 p-0 list-none divide-y divide-arena-borde">
                  {p.talleres.map((t) => (
                    <li key={t.slug} className="py-2 flex flex-wrap items-center justify-between gap-3">
                      <span>
                        <Link to={`/talleres/${t.slug}`}>{t.nombre}</Link> <Ovillos nivel={t.nivel} />
                      </span>
                      {t.precio && <span className="text-sm text-tinta-suave">{formatoMonto(t.precio, p.moneda)} suelto</span>}
                    </li>
                  ))}
                </ul>
              </section>
            </div>
            <aside className="flex-[1_1_320px] min-w-0 flex flex-col gap-4">
              <div className="rounded-xl border border-arena-borde bg-white p-5">
                <span className="text-sm text-tinta-suave">Precio del pack</span>
                <p className="m-0 text-2xl font-semibold">{p.precio ? formatoMonto(p.precio, p.moneda) : "Consultá el precio"}</p>
                {ahorro && (
                  <p className="m-0 mt-1 text-sm text-green-700">
                    Por separado: {formatoMonto(p.precio_por_separado, p.moneda)}
                  </p>
                )}
              </div>
              <FormularioSolicitud pack={p.slug} nombreProducto={`el ${p.nombre}`} />
            </aside>
          </div>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
