import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { actividadesEscuelaApi } from "../api/actividades";
import { campusEscuelaApi } from "../api/campus";
import FormActividad from "../components/actividades/FormActividad";
import Badge from "../components/Badge";
import { CLASES_INPUT } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useCohortesCampus } from "../hooks/useCohortesCampus";
import { CLASES_ACCION, PAGE_CONTAINER } from "../styles/layout";
import { formatoFecha, mensajeDeError } from "../utils/formato";

const cuantas = (n) => (n === 1 ? "1 entrega" : `${n} entregas`);

/** Actividades de una cohorte (permiso puede_gestionar_campus). */
export default function PanelActividades() {
  const { ediciones, edicionId, setEdicionId, error: errorCohortes } = useCohortesCampus();
  const [datos, setDatos] = useState({ edicion: null, modulos: [], actividades: [] });
  const [error, setError] = useState(null);
  const [editando, setEditando] = useState(null); // {actividad} | {}

  const pedido = useRef(0);

  const cargar = useCallback(async () => {
    if (!edicionId) return;
    const este = ++pedido.current;
    try {
      const [m, a] = await Promise.all([campusEscuelaApi.modulos(edicionId), actividadesEscuelaApi.listar(edicionId)]);
      if (este !== pedido.current) return; // llegó tarde: ya se eligió otra cohorte
      setDatos({ edicion: edicionId, modulos: m.data, actividades: a.data });
      setError(null);
    } catch (e) {
      if (este !== pedido.current) return;
      setError(mensajeDeError(e, "No pudimos cargar las actividades."));
    }
  }, [edicionId]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const listo = datos.edicion !== null && datos.edicion === edicionId;
  const { modulos, actividades } = datos;

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} w-full py-8 flex flex-col gap-6 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display font-bold text-3xl m-0">Actividades</h1>
          {listo && modulos.length > 0 && (
            <button type="button" onClick={() => setEditando({})} className="min-h-11 rounded-lg bg-cochinilla px-5 font-semibold text-white">
              + Nueva actividad
            </button>
          )}
        </div>
        {ediciones.length > 1 && (
          <label className="flex max-w-md flex-col gap-1.5 text-sm font-medium">
            Cohorte
            <select className={CLASES_INPUT} value={edicionId ?? ""} onChange={(e) => setEdicionId(Number(e.target.value))}>
              {ediciones.map((e) => <option key={e.id} value={e.id}>{e.curso} · {e.nombre}</option>)}
            </select>
          </label>
        )}
        {(error || errorCohortes) && <p className="m-0 text-cochinilla" role="alert">{error || errorCohortes}</p>}
        {!listo && !error && !errorCohortes && <p className="m-0 text-tinta-suave">Cargando…</p>}
        {listo && modulos.length === 0 && (
          <p className="m-0">
            Las actividades van adentro de un módulo. <Link to="/panel/campus">Creá el primero en Clases y material</Link>.
          </p>
        )}
        {listo && modulos.length > 0 && actividades.length === 0 && <p className="m-0 text-tinta-suave">Todavía no hay actividades.</p>}
        {listo && modulos.filter((m) => actividades.some((a) => a.modulo === m.id)).map((m) => (
          <section key={m.id} className="rounded-xl border border-arena-borde bg-white p-4 sm:p-6">
            <h2 className="font-display font-semibold text-xl m-0">{m.titulo}</h2>
            <ul className="m-0 list-none divide-y divide-arena-borde p-0">
              {actividades.filter((a) => a.modulo === m.id).map((a) => (
                <li key={a.id} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-4">
                  <div className="flex min-w-0 flex-col gap-1">
                    <Link to={`/panel/actividades/${a.id}`} className={`${CLASES_ACCION} font-semibold`}>{a.titulo}</Link>
                    <span className="text-sm text-tinta-suave">
                      {a.fecha_limite ? `Hasta el ${formatoFecha(a.fecha_limite)} · ` : ""}{a.total_entregas ? cuantas(a.total_entregas) : "Sin entregas"}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    {!a.publicada && <Badge>Oculta</Badge>}
                    {a.por_corregir > 0 && <Badge color="blue">{a.por_corregir} por corregir</Badge>}
                    <button type="button" onClick={() => setEditando({ actividad: a })} aria-label={`Editar ${a.titulo}`} className={`${CLASES_ACCION} text-sm text-cochinilla underline`}>Editar</button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </main>
      {editando && (
        <FormActividad
          actividad={editando.actividad}
          modulos={modulos}
          onCerrar={() => setEditando(null)}
          onGuardado={() => {
            setEditando(null);
            cargar();
          }}
        />
      )}
      <PiePagina />
    </div>
  );
}
