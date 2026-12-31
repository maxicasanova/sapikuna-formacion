import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { interesadasApi } from "../api/interesadas";
import { CLASES_INPUT } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { CLASES_ACCION, PAGE_CONTAINER } from "../styles/layout";
import { formatoFechaHora, mensajeDeError, mensajeDeErrorBlob } from "../utils/formato";

/** Lista de interesadas ("Avisame cuando abra"). Ver: puede_ver_inscripciones;
 * exportar: puede_exportar_inscripciones; avisar y dar de baja: puede_gestionar_inscripciones. */
export default function Interesadas() {
  const { usuario } = useAuth();
  const permisos = usuario?.permisos ?? {};
  const [lista, setLista] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [aviso, setAviso] = useState(null);
  const [error, setError] = useState(null);
  const [confirmando, setConfirmando] = useState(false);
  const [enviando, setEnviando] = useState(false);
  // { puede_avisar, motivo }: null mientras carga o si falló (el 409 del aviso sigue de resguardo).
  const [estadoAviso, setEstadoAviso] = useState(null);
  const [elegida, setElegida] = useState(null);
  const residencias = [...new Map(lista.filter((i) => i.residencia).map((i) => [i.residencia, i.residencia_nombre]))];
  // null: la lista de la formación. También si la elegida se quedó sin nadie (se dio de baja a la última).
  const residencia = residencias.some(([id]) => id === elegida) ? elegida : null;
  const puedeGestionar = Boolean(permisos.puede_gestionar_inscripciones);

  const cargar = useCallback(async () => {
    try {
      const { data } = await interesadasApi.listar();
      setLista(data);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    if (!puedeGestionar) return undefined;
    // Una respuesta que llega tarde (ya se eligió otra lista) se descarta.
    let vigente = true;
    setEstadoAviso(null);
    interesadasApi
      .estadoAviso(residencia)
      .then(({ data }) => vigente && setEstadoAviso(data))
      .catch(() => {});
    return () => {
      vigente = false;
    };
  }, [puedeGestionar, residencia]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const visibles = lista.filter((i) => (i.residencia ?? null) === residencia);
  const pendientes = visibles.filter((i) => !i.avisada_en);

  function elegirLista(e) {
    setElegida(Number(e.target.value) || null);
    setConfirmando(false);
    setAviso(null);
    setError(null);
  }

  async function avisar() {
    setEnviando(true);
    setAviso(null);
    try {
      const { data } = await interesadasApi.avisar(residencia);
      setAviso(`Listo: les escribimos a ${data.avisadas} ${data.avisadas === 1 ? "persona" : "personas"}.`);
      setConfirmando(false);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e, "No se pudo avisar."));
      setConfirmando(false);
    } finally {
      setEnviando(false);
    }
  }

  async function exportar() {
    try {
      const { data } = await interesadasApi.exportar();
      const url = URL.createObjectURL(data);
      const enlace = document.createElement("a");
      enlace.href = url;
      enlace.download = "interesadas.csv";
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      setError(await mensajeDeErrorBlob(e, "No pudimos exportar la lista."));
    }
  }

  async function borrar(id) {
    try {
      await interesadasApi.borrar(id);
      cargar();
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-5 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <Link to="/panel" className={`${CLASES_ACCION} text-sm`}>← Inscriptas</Link>
            <h1 className="font-display font-bold text-3xl m-0">Interesadas</h1>
            <p className="m-0 mt-1 text-sm text-tinta-suave">
              {residencia
                ? "Les interesa esta residencia. Reciben un solo aviso, con la fecha, el lugar y la descripción que cargaste. Anotarse no reserva un lugar."
                : 'Dejaron su email en la página ("Avisame cuando abra" o "Quiero recibir información"). Todas reciben una vez el aviso de apertura; las que pidieron información aceptaron además recibir novedades.'}
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            {residencias.length > 0 && (
              <select aria-label="Lista" className={CLASES_INPUT} value={residencia ?? ""} onChange={elegirLista} disabled={enviando}>
                <option value="">Formación</option>
                {residencias.map(([id, nombre]) => <option key={id} value={id}>{nombre}</option>)}
              </select>
            )}
            {permisos.puede_exportar_inscripciones && (
              <button type="button" onClick={exportar} className="px-4 min-h-[44px] rounded-lg border border-arena-linea font-medium">
                Descargar planilla
              </button>
            )}
            {puedeGestionar && pendientes.length > 0 && !confirmando && estadoAviso?.puede_avisar !== false && (
              <button type="button" onClick={() => setConfirmando(true)} className="px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">
                {pendientes.length === 1 ? "Avisar a la pendiente" : `Avisar a las ${pendientes.length} pendientes`}
              </button>
            )}
          </div>
        </div>

        {puedeGestionar && pendientes.length > 0 && estadoAviso?.puede_avisar === false && (
          <p className="m-0 rounded-xl bg-arena p-4 text-sm">
            {estadoAviso.motivo}
            {residencia
              ? " Se carga en Residencias."
              : " Revisá en Configuración la cohorte de la página principal; cuando esté abierta vas a poder avisarles desde acá."}
          </p>
        )}

        {confirmando && (
          <div className="rounded-xl border border-arena-borde bg-white p-4 flex flex-wrap items-center gap-3" role="alertdialog" aria-label="Confirmar aviso">
            <span className="text-sm">
              {residencia
                ? "Les mandamos un solo email con la fecha, el lugar y la descripción de la residencia. Es el único aviso que reciben: si la fecha todavía no está definida, conviene esperar."
                : "Les mandamos un email con el link para inscribirse en la cohorte de la página principal. La inscripción tiene que estar abierta."}
            </span>
            <button type="button" onClick={avisar} disabled={enviando} className="px-4 min-h-[40px] rounded-lg bg-cochinilla text-white font-semibold">
              {enviando ? "Enviando…" : "Sí, avisar"}
            </button>
            <button type="button" onClick={() => setConfirmando(false)} className={`${CLASES_ACCION} px-2 underline text-sm`}>Cancelar</button>
          </div>
        )}
        {aviso && <p className="m-0 text-sm text-green-800" role="status">{aviso}</p>}
        {error && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}

        <section className="rounded-xl border border-arena-borde bg-white p-4 sm:p-5">
          {cargando ? (
            <p className="m-0 text-tinta-suave">Cargando…</p>
          ) : visibles.length === 0 ? (
            <p className="m-0 text-tinta-suave">Todavía no se anotó nadie.</p>
          ) : (
            <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
              {visibles.map((i) => (
                <li key={i.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-col">
                    <strong>{i.nombre}</strong>
                    <span className="text-sm text-tinta-suave [overflow-wrap:anywhere]">
                      {i.email} · se anotó el {formatoFechaHora(i.created_at)}
                      {i.motivo === "informacion" && " · pidió recibir información"}
                    </span>
                  </div>
                  <div className="flex items-center gap-3 text-sm">
                    {i.avisada_en ? (
                      <span className="text-green-800">Avisada el {formatoFechaHora(i.avisada_en)}</span>
                    ) : (
                      <span className="text-tinta-suave">Pendiente</span>
                    )}
                    {permisos.puede_gestionar_inscripciones && (
                      <button type="button" onClick={() => borrar(i.id)} className={`${CLASES_ACCION} text-red-700 underline`} aria-label={`Dar de baja a ${i.nombre}`}>
                        Dar de baja
                      </button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
      <PiePagina />
    </div>
  );
}
