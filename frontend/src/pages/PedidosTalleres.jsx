import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { accesosApi } from "../api/talleres";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import Seccion from "../components/configuracion/Seccion";
import DarAcceso from "../components/talleres/panel/DarAcceso";
import { CLASES_INPUT } from "../components/Campo";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";
import { formatoFechaHora, mensajeDeError, mensajeDeErrorBlob } from "../utils/formato";

/** Pedidos de talleres y quién tiene acceso. Ver: puede_ver_inscripciones;
 * dar, quitar y marcar atendido: puede_gestionar_inscripciones; CSV: puede_exportar_inscripciones. */
export default function PedidosTalleres() {
  const { usuario } = useAuth();
  const permisos = usuario?.permisos ?? {};
  const puedeGestionar = Boolean(permisos.puede_gestionar_inscripciones);
  const [talleres, setTalleres] = useState([]);
  const [solicitudes, setSolicitudes] = useState([]);
  const [accesos, setAccesos] = useState([]);
  const [filtro, setFiltro] = useState({ taller: "", search: "", vigentes: "1" });
  const [verAtendidas, setVerAtendidas] = useState(false);
  const [desdeSolicitud, setDesdeSolicitud] = useState(null);
  const [quitando, setQuitando] = useState(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);

  const params = Object.fromEntries(Object.entries(filtro).filter(([, v]) => v));

  const cargarAccesos = useCallback(async (p) => {
    try {
      const { data } = await accesosApi.listar(p);
      setAccesos(data);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e, "No pudimos cargar los accesos."));
    }
  }, []);

  const cargarSolicitudes = useCallback(async (todas) => {
    try {
      const { data } = await accesosApi.solicitudes(todas ? {} : { pendientes: "1" });
      setSolicitudes(data);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e, "No pudimos cargar los pedidos."));
    }
  }, []);

  useEffect(() => {
    accesosApi
      .talleres()
      .then(({ data }) => setTalleres(data))
      .catch((e) => setError(mensajeDeError(e)))
      .finally(() => setCargando(false));
  }, []);

  useEffect(() => {
    cargarSolicitudes(verAtendidas);
  }, [verAtendidas, cargarSolicitudes]);

  const clave = JSON.stringify(params);
  useEffect(() => {
    const id = setTimeout(() => cargarAccesos(JSON.parse(clave)), 250);
    return () => clearTimeout(id);
  }, [clave, cargarAccesos]);

  function recargar() {
    cargarSolicitudes(verAtendidas);
    cargarAccesos(params);
  }

  async function atender(id) {
    try {
      await accesosApi.atender(id);
      cargarSolicitudes(verAtendidas);
    } catch (e) {
      setError(mensajeDeError(e, "No se pudo marcar el pedido."));
    }
  }

  async function quitar(id) {
    try {
      await accesosApi.quitar(id);
      setQuitando(null);
      cargarAccesos(params);
    } catch (e) {
      setError(mensajeDeError(e, "No se pudo quitar el acceso."));
    }
  }

  async function exportar() {
    try {
      const { data } = await accesosApi.exportar(params);
      const url = URL.createObjectURL(data);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = "accesos-talleres.csv";
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      setError(await mensajeDeErrorBlob(e, "No pudimos exportar la lista."));
    }
  }

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display font-bold text-3xl m-0">Talleres: pedidos y accesos</h1>
          {permisos.puede_gestionar_talleres && <Link to="/panel/talleres" className="text-sm font-medium">Editar talleres →</Link>}
        </div>
        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && <p className="text-cochinilla" role="alert">{error}</p>}

        <Seccion
          titulo="Pedidos"
          descripcion="Llegan desde la página de cada taller. Respondé por email con el precio y la forma de pago; cuando se acredite, dale acceso."
          acciones={
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={verAtendidas} onChange={(e) => setVerAtendidas(e.target.checked)} /> Ver también los atendidos
            </label>
          }
        >
          {solicitudes.length === 0 && <p className="m-0 text-sm text-tinta-suave">No hay pedidos pendientes.</p>}
          <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
            {solicitudes.map((s) => (
              <li key={s.id} className="py-3 flex flex-wrap items-start justify-between gap-3">
                <div className="flex flex-col text-sm">
                  <strong className="text-base">{s.que_pidio}</strong>
                  <span>
                    {s.nombre} · <a href={`mailto:${s.email}`}>{s.email}</a> · {s.pais}{s.ciudad ? `, ${s.ciudad}` : ""}
                  </span>
                  {s.mensaje && <span className="text-tinta-media whitespace-pre-line">“{s.mensaje}”</span>}
                  <span className="text-xs text-tinta-suave">
                    {formatoFechaHora(s.created_at)}
                    {s.atendida_en && ` · Atendido el ${formatoFechaHora(s.atendida_en)}${s.atendida_por ? ` por ${s.atendida_por}` : ""}`}
                  </span>
                </div>
                {puedeGestionar && !s.atendida_en && (
                  <div className="flex gap-3 text-sm">
                    <button type="button" onClick={() => setDesdeSolicitud({ ...s })} className="underline font-medium" aria-label={`Dar acceso a ${s.nombre}`}>
                      Dar acceso
                    </button>
                    <button type="button" onClick={() => atender(s.id)} className="underline" aria-label={`Marcar atendido el pedido de ${s.nombre}`}>
                      Marcar atendido
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        </Seccion>

        {puedeGestionar && (
          <Seccion
            titulo="Dar acceso"
            descripcion="Si la persona todavía no tiene cuenta, se crea y le llega un email para elegir su contraseña."
          >
            <DarAcceso talleres={talleres} desdeSolicitud={desdeSolicitud} onListo={() => { setDesdeSolicitud(null); recargar(); }} />
          </Seccion>
        )}

        <Seccion
          titulo="Quién tiene acceso"
          acciones={
            permisos.puede_exportar_inscripciones && (
              <button type="button" onClick={exportar} className="px-4 min-h-[44px] rounded-lg border border-arena-linea font-medium">
                Exportar CSV
              </button>
            )
          }
        >
          <div className="flex flex-wrap gap-3 items-center">
            <select aria-label="Filtrar por taller" className={`${CLASES_INPUT} max-w-xs`} value={filtro.taller} onChange={(e) => setFiltro({ ...filtro, taller: e.target.value })}>
              <option value="">Todos los talleres</option>
              {talleres.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}
            </select>
            <input aria-label="Buscar por email" placeholder="Buscar por email" className={`${CLASES_INPUT} max-w-xs`} value={filtro.search} onChange={(e) => setFiltro({ ...filtro, search: e.target.value })} />
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={filtro.vigentes !== "1"} onChange={(e) => setFiltro({ ...filtro, vigentes: e.target.checked ? "" : "1" })} /> Ver también los quitados
            </label>
          </div>
          {accesos.length === 0 && <p className="m-0 text-sm text-tinta-suave">No hay accesos.</p>}
          <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
            {accesos.map((a) => (
              <li key={a.id} className={`py-3 flex flex-wrap items-center justify-between gap-3 ${a.revocado_en ? "opacity-60" : ""}`}>
                <div className="flex flex-col text-sm">
                  <span>
                    <strong>{a.alumna.email}</strong>
                    {(a.alumna.nombre || a.alumna.apellido) && ` · ${a.alumna.nombre} ${a.alumna.apellido}`.trimEnd()}
                    {!a.alumna.cuenta_activada && <span className="text-xs text-tinta-suave"> (sin contraseña: entra con Google o con el link del email)</span>}
                  </span>
                  <span>{a.taller.nombre}</span>
                  <span className="text-xs text-tinta-suave">
                    {a.origen_display} · {formatoFechaHora(a.otorgado_en)}
                    {a.otorgado_por ? ` por ${a.otorgado_por}` : ""}
                    {a.nota ? ` · ${a.nota}` : ""}
                    {a.revocado_en && ` · Quitado el ${formatoFechaHora(a.revocado_en)}`}
                  </span>
                </div>
                {puedeGestionar && !a.revocado_en && (
                  quitando === a.id ? (
                    <span className="flex gap-3 text-sm">
                      <span>¿Quitarle el acceso?</span>
                      <button type="button" onClick={() => quitar(a.id)} className="text-red-700 underline">Sí, quitar</button>
                      <button type="button" onClick={() => setQuitando(null)} className="underline">No</button>
                    </span>
                  ) : (
                    <button type="button" onClick={() => setQuitando(a.id)} className="text-red-700 underline text-sm" aria-label={`Quitar acceso de ${a.alumna.email} a ${a.taller.nombre}`}>
                      Quitar acceso
                    </button>
                  )
                )}
              </li>
            ))}
          </ul>
        </Seccion>
      </main>
      <PiePagina />
    </div>
  );
}
