import { Link } from "react-router-dom";
import { useCallback, useEffect, useRef, useState } from "react";
import { panelApi } from "../api/panel";
import Badge from "../components/Badge";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import FichaInscripcion from "../components/panel/FichaInscripcion";
import TarjetasResumen from "../components/panel/TarjetasResumen";
import { CLASES_INPUT } from "../components/Campo";
import { useAuth } from "../context/AuthContext";
import { CLASES_ACCION, PAGE_CONTAINER } from "../styles/layout";
import { COLOR_ESTADO } from "../utils/estados";
import { formatoFecha, mensajeDeError, mensajeDeErrorBlob } from "../utils/formato";

const FILTROS = [
  ["", "Todas"],
  ["confirmada", "Pago confirmado"],
  ["pendiente_pago", "Pago pendiente"],
  ["lista_espera", "Lista de espera"],
  ["vencida", "Vencidas"],
  ["cancelada", "Canceladas"],
];

export default function Panel() {
  const { usuario } = useAuth();
  const permisos = usuario?.permisos ?? {};
  const [ediciones, setEdiciones] = useState([]);
  const [edicionId, setEdicionId] = useState(null);
  const [resumen, setResumen] = useState(null);
  const [lista, setLista] = useState({ results: [], count: 0, next: null, previous: null });
  const [estado, setEstado] = useState("");
  const [busqueda, setBusqueda] = useState("");
  const [busquedaAplicada, setBusquedaAplicada] = useState("");
  const [pagina, setPagina] = useState(1);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);
  const [ficha, setFicha] = useState(null);
  const [aviso, setAviso] = useState(null);
  const [abriendoFicha, setAbriendoFicha] = useState(false);
  // Solo vale la respuesta del último pedido (evita que un filtro viejo pise al actual).
  const ultimoPedido = useRef(0);

  useEffect(() => {
    // Arranca en la cohorte de la página principal; se puede elegir cualquier otra.
    panelApi
      .ediciones()
      .then(({ data }) => {
        setEdiciones(data);
        setEdicionId((data.find((e) => e.destacada) ?? data[0])?.id ?? null);
      })
      .catch((e) => setError(mensajeDeError(e, "No pudimos cargar las cohortes.")));
  }, []);

  useEffect(() => {
    const t = setTimeout(() => {
      setBusquedaAplicada(busqueda.trim());
      setPagina(1);
    }, 300);
    return () => clearTimeout(t);
  }, [busqueda]);

  const edicion = ediciones.find((e) => e.id === edicionId) ?? null;

  const cargar = useCallback(async () => {
    if (!edicion) return;
    const pedido = ++ultimoPedido.current;
    setCargando(true);
    try {
      const params = { edicion: edicion.id, page: pagina };
      if (estado) params.estado = estado;
      if (busquedaAplicada) params.search = busquedaAplicada;
      const [respLista, respResumen] = await Promise.all([panelApi.listar(params), panelApi.resumen(edicion.id)]);
      if (pedido !== ultimoPedido.current) return;
      setLista(respLista.data);
      setResumen(respResumen.data);
      setError(null);
    } catch (e) {
      if (pedido === ultimoPedido.current) setError(mensajeDeError(e, "No pudimos cargar las inscripciones."));
    } finally {
      if (pedido === ultimoPedido.current) setCargando(false);
    }
  }, [edicion, pagina, estado, busquedaAplicada]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  async function exportar() {
    try {
      const { data } = await panelApi.exportar(edicion.id);
      const url = URL.createObjectURL(data);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = `inscripciones-${edicion.slug}.csv`;
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      setAviso(await mensajeDeErrorBlob(e, "No pudimos exportar la planilla."));
    }
  }

  async function copiarLink() {
    const link = `${window.location.origin}/inscripcion/${edicion.slug}`;
    try {
      await navigator.clipboard.writeText(link);
      setAviso("Link de inscripción copiado.");
    } catch {
      setAviso(link);
    }
  }

  async function abrirFicha(id) {
    if (abriendoFicha) return;
    setAbriendoFicha(true);
    try {
      const { data } = await panelApi.detalle(id);
      setFicha(data);
    } catch (e) {
      setAviso(mensajeDeError(e));
    } finally {
      setAbriendoFicha(false);
    }
  }

  function alActualizar(data) {
    setFicha(data);
    cargar();
  }

  const totalPaginas = Math.max(1, Math.ceil(lista.count / 50));

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display font-bold text-3xl m-0">Inscriptas</h1>
            <Link to="/panel/interesadas" className={`${CLASES_ACCION} text-sm`}>Ver interesadas ("Avisame cuando abra")</Link>
          </div>
          {ediciones.length > 0 && (
            <select
              aria-label="Cohorte"
              className={`${CLASES_INPUT} max-w-md`}
              value={edicionId ?? ""}
              onChange={(e) => {
                setEdicionId(Number(e.target.value));
                setPagina(1);
              }}
            >
              {ediciones.map((e) => (
                <option key={e.id} value={e.id}>{e.curso.nombre} · {e.nombre}</option>
              ))}
            </select>
          )}
          <div className="flex flex-wrap gap-3">
            {permisos.puede_exportar_inscripciones && (
              <button type="button" onClick={exportar} disabled={!edicion} className="px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">
                Exportar a planilla
              </button>
            )}
            <button type="button" onClick={copiarLink} disabled={!edicion} className="px-4 min-h-[44px] rounded-lg border border-arena-linea bg-white font-medium">
              Copiar link de inscripción
            </button>
          </div>
        </div>
        {aviso && <p className="m-0 text-sm rounded-lg bg-arena px-4 py-2" role="status">{aviso}</p>}

        <TarjetasResumen resumen={resumen} />

        <div className="rounded-xl border border-arena-borde bg-white">
          <div className="p-4 flex flex-wrap items-center gap-3 border-b border-arena-borde">
            <input
              type="search"
              aria-label="Buscar inscriptas"
              placeholder="Buscar por nombre, email o DNI"
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
              className="flex-[1_1_260px] min-h-[40px] px-3 border border-arena-linea rounded-lg"
            />
            <div className="flex flex-wrap gap-2">
              {FILTROS.map(([valor, texto]) => (
                <button
                  key={valor}
                  type="button"
                  aria-pressed={estado === valor}
                  onClick={() => {
                    setEstado(valor);
                    setPagina(1);
                  }}
                  className={`px-3 min-h-11 sm:min-h-[36px] rounded-full text-sm ${estado === valor ? "bg-tinta text-white" : "bg-arena text-tinta"}`}
                >
                  {texto}
                </button>
              ))}
            </div>
          </div>
          {error ? (
            <p className="p-6 text-cochinilla" role="alert">{error}</p>
          ) : (
            <div className="overflow-x-auto">
              {/* En el celular cada fila se muestra como tarjeta: así no hay que
                  correr la tabla de costado para llegar a "Ver ficha". */}
              <table className="block sm:table w-full border-collapse">
                <thead className="hidden sm:table-header-group">
                  <tr className="text-left text-[13px] text-tinta-suave">
                    <th className="px-4 py-3 font-semibold">Alumna</th>
                    <th className="px-4 py-3 font-semibold">País / provincia</th>
                    <th className="px-4 py-3 font-semibold">Plan</th>
                    <th className="px-4 py-3 font-semibold">Estado</th>
                    <th className="px-4 py-3 font-semibold">Inscripción</th>
                    <th className="px-4 py-3" />
                  </tr>
                </thead>
                <tbody className="block sm:table-row-group">
                  {lista.results.map((i) => (
                    <tr key={i.id} className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-3 gap-y-1 border-t border-arena-borde p-4 text-sm sm:table-row sm:p-0">
                      <td className="sm:px-4 sm:py-3">
                        <div className="flex flex-col [overflow-wrap:anywhere] sm:[overflow-wrap:normal]">
                          <strong>{i.alumna.nombre} {i.alumna.apellido}</strong>
                          <span className="text-tinta-suave">{i.alumna.email}</span>
                        </div>
                      </td>
                      <td className="order-3 col-span-2 text-tinta-suave sm:text-tinta sm:px-4 sm:py-3">{[i.pais, i.provincia_ciudad].filter(Boolean).join(" / ")}</td>
                      <td className="order-4 col-span-2 text-tinta-suave sm:text-tinta sm:px-4 sm:py-3">{i.plan.nombre}</td>
                      <td className="order-2 sm:px-4 sm:py-3"><Badge color={COLOR_ESTADO[i.estado]}>{i.estado_display}</Badge></td>
                      <td className="order-5 self-center text-tinta-suave sm:text-tinta sm:px-4 sm:py-3 whitespace-nowrap">{formatoFecha(i.created_at)}</td>
                      <td className="order-6 sm:px-4 sm:py-3 text-right">
                        <button type="button" onClick={() => abrirFicha(i.id)} disabled={abriendoFicha} className={`${CLASES_ACCION} text-cochinilla underline disabled:opacity-50`}>Ver ficha</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!cargando && lista.results.length === 0 && (
                <p className="p-6 text-tinta-suave">No hay inscripciones con estos filtros.</p>
              )}
              {cargando && <p className="p-6 text-tinta-suave">Cargando…</p>}
            </div>
          )}
          {lista.count > 50 && (
            <div className="p-4 flex items-center justify-between text-sm border-t border-arena-borde">
              <button type="button" disabled={!lista.previous} onClick={() => setPagina((p) => p - 1)} className="min-h-11 disabled:opacity-40">← Anterior</button>
              <span>Página {pagina} de {totalPaginas}</span>
              <button type="button" disabled={!lista.next} onClick={() => setPagina((p) => p + 1)} className="min-h-11 disabled:opacity-40">Siguiente →</button>
            </div>
          )}
        </div>
      </main>
      {ficha && (
        <FichaInscripcion
          inscripcion={ficha}
          puedeGestionar={!!permisos.puede_gestionar_inscripciones}
          onCerrar={() => setFicha(null)}
          onActualizada={alActualizar}
        />
      )}
      <PiePagina />
    </div>
  );
}
