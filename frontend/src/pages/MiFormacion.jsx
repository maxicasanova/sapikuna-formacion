import { useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { campusApi } from "../api/campus";
import ActividadesAlumna from "../components/actividades/ActividadesAlumna";
import ProgramaSemanal from "../components/campus/ProgramaSemanal";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { PAGE_CONTAINER } from "../styles/layout";
import { diaYHora, formatoFecha, tamanioLegible } from "../utils/formato";

function Clase({ clase, pasada }) {
  return (
    <li className={`py-3 flex flex-wrap items-center justify-between gap-3 ${clase.cancelada ? "opacity-60" : ""}`}>
      <div className="flex flex-col">
        <span className="text-sm text-tinta-suave first-letter:uppercase">
          {diaYHora(clase.inicio)} · {clase.tipo_display}{clase.lugar && clase.tipo === "presencial" ? ` · ${clase.lugar}` : ""}
        </span>
        <strong className={clase.cancelada ? "line-through" : ""}>{clase.titulo}</strong>
        {clase.modulo && <span className="text-xs text-tinta-suave">{clase.modulo}</span>}
      </div>
      <div className="flex items-center gap-3 text-sm">
        {clase.cancelada && <span className="text-red-700 font-medium">Suspendida</span>}
        {!clase.cancelada && !pasada && clase.link_reunion && (
          <a href={clase.link_reunion} target="_blank" rel="noopener noreferrer" className="px-3 min-h-[36px] inline-flex items-center rounded-lg bg-cochinilla text-white font-semibold no-underline hover:text-white">
            Entrar a la clase
          </a>
        )}
        {pasada && clase.link_grabacion && (
          <a href={clase.link_grabacion} target="_blank" rel="noopener noreferrer">Ver grabación</a>
        )}
      </div>
    </li>
  );
}

export default function MiFormacion() {
  const { edicionId } = useParams();
  const { key: visita } = useLocation(); // cambia también al tocar un aviso que lleva a esta misma página
  const [estado, setEstado] = useState({ datos: null, cargando: true, error: null });

  useEffect(() => {
    let activo = true;
    campusApi
      .miFormacion(edicionId)
      .then(({ data }) => activo && setEstado({ datos: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ datos: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [edicionId, visita]);

  const { datos, cargando, error } = estado;
  const ahora = Date.now();
  const proximas = datos?.clases.filter((c) => new Date(c.inicio).getTime() + c.duracion_minutos * 60000 >= ahora) ?? [];
  const pasadas = datos?.clases.filter((c) => new Date(c.inicio).getTime() + c.duracion_minutos * 60000 < ahora).reverse() ?? [];

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1 flex flex-col gap-6`}>
        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && (
          <p>
            {error?.response?.status === 404
              ? "Esta sección es para inscriptas con la inscripción confirmada."
              : "No pudimos cargar tu formación. Probá de nuevo en un rato."}{" "}
            <Link to="/mis-inscripciones">Ver mis inscripciones</Link>
          </p>
        )}
        {datos && (
          <>
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <span className="text-sm text-tinta-suave">{datos.edicion.nombre}</span>
                <h1 className="font-display font-bold text-3xl m-0">{datos.edicion.curso}</h1>
              </div>
              {datos.edicion.link_whatsapp && (
                <a href={datos.edicion.link_whatsapp} target="_blank" rel="noopener noreferrer" className="px-4 min-h-[44px] inline-flex items-center rounded-lg border border-arena-linea bg-white font-medium no-underline text-tinta">
                  Grupo de WhatsApp para dudas
                </a>
              )}
            </div>

            <section className="rounded-xl border border-arena-borde bg-white p-6">
              <h2 className="font-display font-semibold text-xl m-0">Próximas clases</h2>
              {proximas.length ? (
                <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
                  {proximas.map((c) => <Clase key={c.id} clase={c} />)}
                </ul>
              ) : (
                <p className="text-sm text-tinta-suave mb-0">Todavía no hay clases programadas. Te avisamos por email cuando haya cambios.</p>
              )}
            </section>

            <ActividadesAlumna key={edicionId} edicionId={edicionId} />

            <ProgramaSemanal modulos={datos.modulos} />

            <section className="rounded-xl border border-arena-borde bg-white p-6">
              <h2 className="font-display font-semibold text-xl m-0">Material</h2>
              {datos.modulos.length === 0 && <p className="text-sm text-tinta-suave mb-0">Todavía no hay material cargado.</p>}
              <div className="flex flex-col gap-5 mt-3">
                {datos.modulos.map((m) => (
                  <div key={m.id}>
                    <h3 className="font-semibold m-0">{m.titulo}</h3>
                    {m.descripcion && <p className="text-sm text-tinta-media my-1">{m.descripcion}</p>}
                    {!m.disponible ? (
                      <p className="text-sm text-tinta-suave my-1">Disponible desde el {formatoFecha(m.disponible_desde)}.</p>
                    ) : m.materiales.length ? (
                      <ul className="m-0 mt-2 pl-5 space-y-1">
                        {m.materiales.map((mat) => (
                          <li key={mat.id}>
                            <a href={mat.url} target="_blank" rel="noopener noreferrer">{mat.titulo}</a>
                            <span className="text-xs text-tinta-suave">
                              {" · "}
                              {mat.es_archivo ? `Descargar · ${tamanioLegible(mat.tamanio_bytes)}` : mat.tipo_display}
                            </span>
                            {mat.descripcion && <span className="block text-sm text-tinta-suave">{mat.descripcion}</span>}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-sm text-tinta-suave my-1">Sin material por ahora.</p>
                    )}
                  </div>
                ))}
              </div>
            </section>

            {pasadas.length > 0 && (
              <section className="rounded-xl border border-arena-borde bg-white p-6">
                <h2 className="font-display font-semibold text-xl m-0">Clases anteriores y grabaciones</h2>
                <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
                  {pasadas.map((c) => <Clase key={c.id} clase={c} pasada />)}
                </ul>
              </section>
            )}
          </>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
