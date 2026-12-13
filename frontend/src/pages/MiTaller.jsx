import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { talleresApi } from "../api/talleres";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import VideoYoutube from "../components/talleres/VideoYoutube";
import { PAGE_CONTAINER } from "../styles/layout";
import { duracionLegible, tamanioLegible } from "../utils/formato";

function Materiales({ materiales }) {
  if (!materiales.length) return null;
  return (
    <ul className="m-0 pl-5 space-y-1">
      {materiales.map((m) => (
        <li key={m.id}>
          <a href={m.url} target="_blank" rel="noopener noreferrer">{m.titulo}</a>
          {m.es_archivo && <span className="text-xs text-tinta-suave"> · Descargar · {tamanioLegible(m.tamanio_bytes)}</span>}
        </li>
      ))}
    </ul>
  );
}

/** Un taller con acceso: lista de clases, el video de la elegida y el material. */
export default function MiTaller() {
  const { slug } = useParams();
  const [estado, setEstado] = useState({ taller: null, cargando: true, error: null });
  const [actual, setActual] = useState(0);

  useEffect(() => {
    let activo = true;
    setActual(0);
    setEstado({ taller: null, cargando: true, error: null });
    talleresApi
      .miTaller(slug)
      .then(({ data }) => activo && setEstado({ taller: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ taller: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [slug]);

  const { taller: t, cargando, error } = estado;
  const leccion = t?.lecciones[actual] ?? t?.lecciones[0];

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1 flex flex-col gap-6`}>
        <Link to="/mis-talleres" className="text-sm">← Mis talleres</Link>
        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && (
          <p role="alert">
            {[403, 404].includes(error?.response?.status)
              ? "No tenés acceso a este taller con esta cuenta."
              : "No pudimos cargar el taller. Probá de nuevo en un rato."}
          </p>
        )}
        {t && (
          <>
            <div className="flex flex-wrap items-end justify-between gap-4">
              <h1 className="font-display font-bold text-3xl m-0">{t.nombre}</h1>
              <a
                href={`mailto:${t.email_consultas}?subject=${encodeURIComponent(`Consulta: ${t.nombre}`)}`}
                className="px-4 min-h-[44px] inline-flex items-center rounded-lg border border-arena-linea bg-white font-medium no-underline text-tinta"
              >
                Consultar por email
              </a>
            </div>
            {t.lecciones.length === 0 ? (
              <p className="text-tinta-suave">Todavía no hay clases cargadas.</p>
            ) : (
              <div className="flex flex-wrap gap-6 items-start">
                <section className="flex-[2_1_520px] min-w-0 flex flex-col gap-3">
                  <VideoYoutube key={leccion.id} id={leccion.video} titulo={leccion.titulo} />
                  <h2 className="font-display font-semibold text-xl m-0">{leccion.titulo}</h2>
                  {leccion.descripcion && <p className="m-0 whitespace-pre-line">{leccion.descripcion}</p>}
                  <Materiales materiales={leccion.materiales} />
                  <div className="flex gap-3">
                    {actual > 0 && (
                      <button type="button" onClick={() => setActual(actual - 1)} className="underline text-sm">← Clase anterior</button>
                    )}
                    {actual < t.lecciones.length - 1 && (
                      <button type="button" onClick={() => setActual(actual + 1)} className="underline text-sm">Clase siguiente →</button>
                    )}
                  </div>
                </section>
                <nav aria-label="Clases del taller" className="flex-[1_1_260px] min-w-0 rounded-xl border border-arena-borde bg-white p-4">
                  <ol className="m-0 p-0 list-none flex flex-col gap-1">
                    {t.lecciones.map((l, i) => (
                      <li key={l.id}>
                        <button
                          type="button"
                          onClick={() => setActual(i)}
                          aria-current={i === actual ? "true" : undefined}
                          className={`w-full text-left px-3 py-2 rounded-lg ${i === actual ? "bg-arena font-semibold" : "hover:bg-arena"}`}
                        >
                          {i + 1}. {l.titulo}
                          {l.duracion_minutos ? <span className="block text-xs text-tinta-suave font-normal">{duracionLegible(l.duracion_minutos)}</span> : null}
                        </button>
                      </li>
                    ))}
                  </ol>
                </nav>
              </div>
            )}
            {t.materiales.length > 0 && (
              <section className="rounded-xl border border-arena-borde bg-white p-5">
                <h2 className="font-display font-semibold text-xl m-0 mb-2">Material del taller</h2>
                <Materiales materiales={t.materiales} />
              </section>
            )}
          </>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
