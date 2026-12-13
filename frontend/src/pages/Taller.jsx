import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { talleresApi } from "../api/talleres";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import FormularioSolicitud from "../components/talleres/FormularioSolicitud";
import Ovillos from "../components/talleres/Ovillos";
import VideoYoutube from "../components/talleres/VideoYoutube";
import { PAGE_CONTAINER } from "../styles/layout";
import { duracionLegible, formatoMonto } from "../utils/formato";

/** Página pública de un taller: qué trae, para quién es y el pedido. */
export default function Taller() {
  const { slug } = useParams();
  const [estado, setEstado] = useState({ taller: null, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    setEstado({ taller: null, cargando: true, error: null });
    talleresApi
      .taller(slug)
      .then(({ data }) => activo && setEstado({ taller: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ taller: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [slug]);

  const { taller: t, cargando, error } = estado;

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1 flex flex-col gap-6`}>
        <Link to="/talleres" className="text-sm">← Todos los talleres</Link>
        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && (
          <p role="alert">
            {error?.response?.status === 404 ? "No encontramos ese taller." : "No pudimos cargar el taller. Probá de nuevo en un rato."}
          </p>
        )}
        {t && (
          <div className="flex flex-wrap gap-8 items-start">
            <div className="flex-[1_1_520px] min-w-0 flex flex-col gap-5">
              <div>
                <Ovillos nivel={t.nivel} />
                <h1 className="font-display font-bold text-4xl m-0 mt-1">{t.nombre}</h1>
                {t.bajada && <p className="text-lg text-tinta-media mt-2 mb-0">{t.bajada}</p>}
              </div>
              {t.requisitos && (
                <p className="m-0 rounded-xl bg-arena p-4 text-sm" role="note">
                  <strong>Antes de empezar:</strong> {t.requisitos}
                </p>
              )}
              {t.video_presentacion && <VideoYoutube id={t.video_presentacion} titulo={`Presentación: ${t.nombre}`} />}
              {t.descripcion && <p className="m-0 whitespace-pre-line">{t.descripcion}</p>}
              <section className="rounded-xl border border-arena-borde bg-white p-5">
                <h2 className="font-display font-semibold text-xl m-0">Qué trae</h2>
                <p className="text-sm text-tinta-suave mt-1">
                  {t.cantidad_clases} {t.cantidad_clases === 1 ? "clase grabada" : "clases grabadas"}
                  {t.duracion_total_minutos ? ` (${duracionLegible(t.duracion_total_minutos)})` : ""}. Las ves cuando
                  quieras y son tuyas para siempre.
                </p>
                <ol className="m-0 pl-5 space-y-1">
                  {t.clases.map((c, i) => (
                    <li key={i}>
                      {c.titulo}
                      {c.duracion_minutos ? <span className="text-sm text-tinta-suave"> · {duracionLegible(c.duracion_minutos)}</span> : null}
                    </li>
                  ))}
                </ol>
              </section>
              {t.packs.length > 0 && (
                <p className="m-0 text-sm">
                  También está en {t.packs.map((p, i) => (
                    <span key={p.slug}>
                      {i > 0 && ", "}
                      <Link to={`/talleres/packs/${p.slug}`}>{p.nombre}</Link>
                    </span>
                  ))}.
                </p>
              )}
            </div>
            <aside className="flex-[1_1_320px] min-w-0 flex flex-col gap-4 lg:sticky lg:top-6">
              <div className="rounded-xl border border-arena-borde bg-white p-5">
                <span className="text-sm text-tinta-suave">Precio</span>
                <p className="m-0 text-2xl font-semibold">{t.precio ? formatoMonto(t.precio, t.moneda) : "Consultá el precio"}</p>
              </div>
              <FormularioSolicitud taller={t.slug} nombreProducto={t.nombre} />
            </aside>
          </div>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
