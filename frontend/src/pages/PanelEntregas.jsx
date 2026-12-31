import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { actividadesEscuelaApi } from "../api/actividades";
import CorregirEntrega from "../components/actividades/CorregirEntrega";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { CLASES_ACCION, PAGE_CONTAINER } from "../styles/layout";
import { formatoFecha, mensajeDeError } from "../utils/formato";

/** Entregas de una actividad: corregir, revisar lo corregido y ver quién falta. */
export default function PanelEntregas() {
  const { actividadId } = useParams();
  const { key: visita } = useLocation(); // cambia también al tocar un aviso que lleva a esta misma página
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [filtro, setFiltro] = useState("pendientes");
  const [borradores, setBorradores] = useState({}); // devoluciones sin enviar: sobreviven al filtro y a la recarga
  const pedido = useRef(0);

  const cargar = useCallback(async () => {
    const este = ++pedido.current;
    try {
      const { data } = await actividadesEscuelaApi.entregas(actividadId);
      if (este !== pedido.current) return; // llegó tarde: ya se pidió otra actividad
      setDatos(data);
      setError(null);
    } catch (e) {
      if (este !== pedido.current) return;
      setError(e?.response?.status === 404 ? "Esa actividad ya no existe." : mensajeDeError(e, "No pudimos cargar las entregas."));
    }
  }, [actividadId]);

  useEffect(() => {
    setDatos(null);
    setAviso(null);
    setFiltro("pendientes");
    setBorradores({});
  }, [actividadId]);

  useEffect(() => {
    cargar();
  }, [cargar, visita]);

  const pendientes = datos?.entregas.filter((e) => e.estado === "entregada") ?? [];
  const corregidas = datos?.entregas.filter((e) => e.estado !== "entregada") ?? [];
  const FILTROS = [
    ["pendientes", `Por corregir (${pendientes.length})`],
    ["corregidas", `Corregidas (${corregidas.length})`],
    ["faltan", `Sin entregar (${datos?.faltan.length ?? 0})`],
  ];
  const visibles = filtro === "pendientes" ? pendientes : corregidas;

  function alCorregir(entrega) {
    setBorradores(({ [entrega.id]: _, ...resto }) => resto);
    setDatos((d) => ({ ...d, entregas: d.entregas.map((e) => (e.id === entrega.id ? entrega : e)) }));
    setAviso(`Listo: le avisamos a ${entrega.alumna.nombre}.`);
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} w-full py-8 flex flex-col gap-5 flex-1`}>
        <div>
          <Link to="/panel/actividades" className={`${CLASES_ACCION} text-sm`}>← Actividades</Link>
          {datos && (
            <>
              <h1 className="font-display font-bold text-3xl m-0">{datos.actividad.titulo}</h1>
              <p className="m-0 mt-1 text-sm text-tinta-suave">
                {datos.actividad.modulo_titulo}
                {datos.actividad.fecha_limite && ` · Hasta el ${formatoFecha(datos.actividad.fecha_limite)}`}
              </p>
              <details className="mt-2 text-sm">
                <summary className="inline-flex min-h-11 cursor-pointer items-center underline sm:min-h-0">Ver la consigna</summary>
                <p className="m-0 mt-2 whitespace-pre-wrap [overflow-wrap:anywhere]">{datos.actividad.consigna}</p>
              </details>
            </>
          )}
        </div>
        {error && <p className="m-0 text-cochinilla" role="alert">{error}</p>}
        {!datos && !error && <p className="m-0 text-tinta-suave">Cargando…</p>}
        {datos && (
          <>
            <div className="flex flex-wrap gap-2">
              {FILTROS.map(([valor, texto]) => (
                <button
                  key={valor}
                  type="button"
                  aria-pressed={filtro === valor}
                  onClick={() => {
                    setFiltro(valor);
                    setAviso(null);
                  }}
                  className={`min-h-11 rounded-full px-4 text-sm ${filtro === valor ? "bg-tinta text-white" : "border border-arena-borde bg-white text-tinta"}`}
                >
                  {texto}
                </button>
              ))}
            </div>
            {aviso && <p className="m-0 rounded-lg bg-arena px-4 py-3 text-sm" role="status">{aviso}</p>}
            {filtro === "faltan" ? (
              datos.faltan.length === 0 ? (
                <p className="m-0 text-tinta-suave">Entregaron todas.</p>
              ) : (
                <ul className="m-0 list-none divide-y divide-arena-borde rounded-xl border border-arena-borde bg-white px-4 py-1">
                  {datos.faltan.map((a) => (
                    <li key={a.id} className="flex flex-col py-3">
                      <strong>{a.nombre}</strong>
                      <span className="text-sm text-tinta-suave [overflow-wrap:anywhere]">{a.email}</span>
                    </li>
                  ))}
                </ul>
              )
            ) : visibles.length === 0 ? (
              <p className="m-0 text-tinta-suave">{filtro === "pendientes" ? "No hay entregas por corregir." : "Todavía no corregiste ninguna."}</p>
            ) : (
              <ul className="m-0 flex list-none flex-col gap-4 p-0">
                {visibles.map((e) => (
                  // La clave incluye la versión: si volvió a entregar, se arranca de cero.
                  <CorregirEntrega
                    key={`${e.id}-${e.entregada_en}-${e.corregida_en}`}
                    entrega={e}
                    borrador={borradores[e.id]}
                    onBorrador={(texto) => setBorradores((b) => ({ ...b, [e.id]: texto }))}
                    onCorregida={alCorregir}
                    onCambio={(mensaje) => {
                      setAviso(mensaje);
                      cargar();
                    }}
                  />
                ))}
              </ul>
            )}
          </>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
