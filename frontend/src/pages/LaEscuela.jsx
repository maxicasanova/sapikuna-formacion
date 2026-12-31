import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { publicoApi } from "../api/publico";
import Encabezado from "../components/Encabezado";
import LinksInstagram from "../components/LinksInstagram";
import PiePagina from "../components/PiePagina";
import VideoYoutube from "../components/talleres/VideoYoutube";
import { ESCUELA } from "../config/sitio";
import { CLASES_BOTON_PRINCIPAL, CLASES_BOTON_SECUNDARIO } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";

// Los textos y fotos los edita la escuela desde el panel ("La escuela").
// Una sección sin contenido no se muestra.

const hay = (texto) => Boolean(texto && texto.trim());

export default function LaEscuela() {
  const [estado, setEstado] = useState({ datos: null, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    publicoApi
      .institucional(ESCUELA)
      .then(({ data }) => activo && setEstado({ datos: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ datos: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, []);

  const { datos, cargando, error } = estado;
  const c = datos?.contenido;
  const historia = c?.historia;
  const objetivos = c?.objetivos;
  const lineas = c?.lineas;
  const trayectoria = c?.trayectoria;
  const fotos = (c?.galeria.fotos ?? []).filter((f) => hay(f.foto));
  const videos = c?.galeria.videos ?? [];

  return (
    <div className="font-sans text-tinta bg-white min-h-screen flex flex-col">
      <Encabezado />
      <main className="flex-1">
        {cargando && <p className={`${PAGE_CONTAINER} py-14 m-0 text-tinta-suave`}>Cargando…</p>}
        {error && (
          <p className={`${PAGE_CONTAINER} py-14 m-0 text-cochinilla`} role="alert">
            No pudimos cargar la página. Probá recargar en un rato.
          </p>
        )}

        {c && (
          <>
            <section className={`${PAGE_CONTAINER} pt-14 pb-12 flex flex-wrap gap-12 items-center`}>
              <div className="flex-[1_1_480px] min-w-0 flex flex-col gap-5">
                <span className="text-sm font-semibold text-cochinilla tracking-[0.04em]">LA ESCUELA</span>
                <h1 className="m-0 font-display font-bold text-4xl md:text-[52px] leading-[1.05]">
                  {hay(c.titulo) ? c.titulo : datos.escuela.nombre}
                </h1>
                {hay(c.bajada) && <p className="m-0 text-lg leading-relaxed text-tinta-media">{c.bajada}</p>}
              </div>
              {hay(c.foto_portada) && (
                <img
                  src={c.foto_portada}
                  alt={c.foto_portada_alt || ""}
                  className="flex-[1_1_420px] min-w-0 aspect-[4/3] rounded-xl object-cover"
                />
              )}
            </section>

            {historia.parrafos.length > 0 && (
              <section className="bg-arena">
                <div className={`${PAGE_CONTAINER} py-14 grid gap-8 md:grid-cols-[1fr_2fr]`}>
                  <h2 className="font-display font-bold text-3xl m-0">{hay(historia.titulo) ? historia.titulo : "Nuestra historia"}</h2>
                  <div>
                    {historia.parrafos.map((p, i) => (
                      <p key={i} className="mt-0 mb-4 last:mb-0 text-tinta-media leading-relaxed text-[17px]">{p}</p>
                    ))}
                  </div>
                </div>
              </section>
            )}

            {objetivos.items.length > 0 && (
              <section className={`${PAGE_CONTAINER} pt-16`}>
                {hay(objetivos.titulo) && <h2 className="font-display font-bold text-3xl m-0">{objetivos.titulo}</h2>}
                <ol className="list-none m-0 p-0 mt-8 grid gap-6 grid-cols-[repeat(auto-fit,minmax(240px,1fr))]">
                  {objetivos.items.map((o, i) => (
                    <li key={i} className="border-t-2 border-cochinilla pt-4">
                      <span className="block font-display font-bold text-2xl text-cochinilla">{String(i + 1).padStart(2, "0")}</span>
                      <p className="mt-2 mb-0 text-tinta-media leading-relaxed">{o}</p>
                    </li>
                  ))}
                </ol>
              </section>
            )}

            {lineas.items.length > 0 && (
              <section className={`${PAGE_CONTAINER} pt-16`}>
                {hay(lineas.titulo) && <h2 className="font-display font-bold text-3xl m-0">{lineas.titulo}</h2>}
                {hay(lineas.intro) && <p className="text-tinta-media mt-3 max-w-2xl">{lineas.intro}</p>}
                <div className="grid gap-6 mt-8 grid-cols-[repeat(auto-fit,minmax(280px,1fr))]">
                  {lineas.items.map((l, i) => (
                    <div key={i} className="rounded-xl border border-arena-borde p-6">
                      {hay(l.titulo) && <h3 className="font-display font-semibold text-xl m-0">{l.titulo}</h3>}
                      <p className="text-tinta-media mt-2 mb-0 leading-relaxed">{l.texto}</p>
                    </div>
                  ))}
                </div>
              </section>
            )}

            {trayectoria.hitos.length > 0 && (
              <section className={`${PAGE_CONTAINER} pt-16`}>
                <h2 className="font-display font-bold text-3xl m-0">{hay(trayectoria.titulo) ? trayectoria.titulo : "Recorrido"}</h2>
                <ol className="list-none m-0 p-0 mt-8 border-l-2 border-arena-linea">
                  {trayectoria.hitos.map((h, i) => (
                    <li key={i} className="relative pl-6 pb-7 last:pb-0">
                      <span aria-hidden="true" className="absolute -left-[7px] top-1.5 h-3 w-3 rounded-full bg-cochinilla" />
                      {hay(h.anio) && <span className="block text-sm font-semibold text-cochinilla">{h.anio}</span>}
                      {hay(h.titulo) && <strong className="block font-display text-lg">{h.titulo}</strong>}
                      {hay(h.texto) && <p className="m-0 mt-1 text-tinta-media leading-relaxed">{h.texto}</p>}
                    </li>
                  ))}
                </ol>
              </section>
            )}

            {(fotos.length > 0 || videos.length > 0) && (
              <section className={`${PAGE_CONTAINER} pt-16`}>
                <h2 className="font-display font-bold text-3xl m-0">{hay(c.galeria.titulo) ? c.galeria.titulo : "Galería"}</h2>
                {videos.length > 0 && (
                  <ul className="list-none m-0 p-0 mt-8 grid gap-6 grid-cols-[repeat(auto-fill,minmax(min(100%,320px),1fr))]">
                    {videos.map((v, i) => (
                      <li key={i}>
                        <VideoYoutube id={v.link.split("/").pop()} titulo={hay(v.titulo) ? v.titulo : `Video ${i + 1}`} />
                        {hay(v.titulo) && <p className="mt-2 mb-0 text-sm text-tinta-suave">{v.titulo}</p>}
                      </li>
                    ))}
                  </ul>
                )}
                {/* Columnas tipo mosaico: cada foto se ve entera, con su proporción
                    (las obras no se recortan). */}
                <div className="mt-8 columns-[220px] gap-4">
                  {fotos.map((f, i) => (
                    <figure key={i} className="m-0 mb-4 break-inside-avoid">
                      <img src={f.foto} alt={f.alt || ""} loading="lazy" className="block w-full h-auto rounded-xl" />
                      {hay(f.alt) && <figcaption className="mt-2 text-sm text-tinta-suave">{f.alt}</figcaption>}
                    </figure>
                  ))}
                </div>
              </section>
            )}

            <section className={`${PAGE_CONTAINER} pt-16`}>
              <div className="rounded-2xl bg-arena p-8 md:p-10 flex flex-wrap items-center justify-between gap-6">
                <h2 className="font-display font-bold text-2xl m-0">Aprendé con nosotras</h2>
                <div className="flex flex-wrap gap-3">
                  <Link to="/" className={CLASES_BOTON_PRINCIPAL}>Ver la formación</Link>
                  <Link to="/talleres" className={CLASES_BOTON_SECUNDARIO}>Talleres grabados</Link>
                  <LinksInstagram className={CLASES_BOTON_SECUNDARIO} />
                </div>
              </div>
            </section>
          </>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
