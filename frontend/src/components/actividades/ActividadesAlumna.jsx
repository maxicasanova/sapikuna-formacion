import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { actividadesApi } from "../../api/actividades";
import { formatoFecha, formatoFechaHora, hoyEnArgentina } from "../../utils/formato";
import ArchivosEntrega from "./ArchivosEntrega";
import EstadoEntrega from "./EstadoEntrega";
import FormEntrega from "./FormEntrega";

function Actividad({ actividad, onEntregada }) {
  const [editando, setEditando] = useState(false);
  const [enviada, setEnviada] = useState(false);
  const { entrega } = actividad;
  const pasoLaFecha = actividad.fecha_limite && actividad.fecha_limite < hoyEnArgentina();
  const textoBoton = !entrega ? "Entregar" : entrega.estado === "rehacer" ? "Volver a entregar" : "Cambiar mi entrega";
  const principal = !entrega || entrega.estado === "rehacer";

  return (
    <li className="flex flex-col gap-3 py-5" data-testid={`actividad-${actividad.id}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <span className="text-xs text-tinta-suave">{actividad.modulo}</span>
          <h3 className="m-0 font-semibold">{actividad.titulo}</h3>
          {actividad.fecha_limite && <span className="text-sm text-tinta-suave">Para entregar hasta el {formatoFecha(actividad.fecha_limite)}</span>}
        </div>
        <EstadoEntrega entrega={entrega} />
      </div>
      <p className="m-0 whitespace-pre-wrap text-sm text-tinta-media [overflow-wrap:anywhere]">{actividad.consigna}</p>

      {entrega?.devolucion && (
        <div className="rounded-lg border-l-4 border-cochinilla bg-cochinilla-suave px-4 py-3 text-sm">
          <strong>{entrega.estado === "entregada" ? "Devolución de tu versión anterior" : "Devolución"}</strong>
          <p className="m-0 mt-1 whitespace-pre-wrap [overflow-wrap:anywhere]">{entrega.devolucion}</p>
        </div>
      )}

      {editando ? (
        <FormEntrega
          actividad={actividad}
          onCancelar={() => setEditando(false)}
          onEntregada={(nueva) => {
            onEntregada(nueva);
            setEditando(false);
            setEnviada(true);
          }}
        />
      ) : (
        <>
          {entrega && (
            <div className="flex flex-col gap-2 text-sm">
              <span className="text-tinta-suave">Entregaste el {formatoFechaHora(entrega.entregada_en)}</span>
              {entrega.comentario && <p className="m-0 whitespace-pre-wrap [overflow-wrap:anywhere]">{entrega.comentario}</p>}
              <ArchivosEntrega archivos={entrega.archivos} />
            </div>
          )}
          {enviada && <p className="m-0 text-sm text-green-800" role="status">¡Listo! La escuela ya la puede ver. Te avisamos cuando tengas la devolución.</p>}
          {!entrega && pasoLaFecha && (
            <p className="m-0 text-sm text-tinta-suave">La fecha ya pasó, pero todavía podés entregarla: queda marcada como fuera de término.</p>
          )}
          {entrega?.estado !== "aprobada" && (
            <button
              type="button"
              onClick={() => {
                setEditando(true);
                setEnviada(false);
              }}
              className={`min-h-11 self-start rounded-lg px-4 font-semibold ${principal ? "bg-cochinilla text-white" : "border border-arena-linea bg-white font-medium"}`}
            >
              {textoBoton}
            </button>
          )}
        </>
      )}
    </li>
  );
}

/** Sección "Actividades" de Mi formación. Sin actividades, no aparece. */
export default function ActividadesAlumna({ edicionId }) {
  const { key: visita } = useLocation(); // cambia también al tocar un aviso que lleva a esta misma página
  const [estado, setEstado] = useState({ actividades: [], cargando: true, error: false });

  useEffect(() => {
    let activo = true;
    actividadesApi
      .deCohorte(edicionId)
      .then(({ data }) => activo && setEstado({ actividades: data, cargando: false, error: false }))
      .catch(() => activo && setEstado((e) => ({ ...e, cargando: false, error: true })));
    return () => {
      activo = false;
    };
  }, [edicionId, visita]);

  const { actividades, cargando, error } = estado;
  if (!cargando && !error && !actividades.length) return null;

  const alEntregar = (id) => (entrega) =>
    setEstado((e) => ({ ...e, actividades: e.actividades.map((a) => (a.id === id ? { ...a, entrega } : a)) }));

  return (
    <section className="rounded-xl border border-arena-borde bg-white p-4 sm:p-6">
      <h2 className="font-display font-semibold text-xl m-0">Actividades</h2>
      {cargando && <p className="mb-0 text-sm text-tinta-suave">Cargando…</p>}
      {error && <p className="mb-0 text-sm text-cochinilla" role="alert">No pudimos cargar las actividades. Probá de nuevo en un rato.</p>}
      <ul className="m-0 list-none divide-y divide-arena-borde p-0">
        {actividades.map((a) => <Actividad key={a.id} actividad={a} onEntregada={alEntregar(a.id)} />)}
      </ul>
    </section>
  );
}
