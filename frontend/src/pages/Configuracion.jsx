import { useCallback, useEffect, useState } from "react";
import { ofertaApi } from "../api/oferta";
import FormCohorte from "../components/configuracion/FormCohorte";
import FormCurso from "../components/configuracion/FormCurso";
import FormDatosEscuela from "../components/configuracion/FormDatosEscuela";
import FormTema from "../components/configuracion/FormTema";
import ListaPlanes from "../components/configuracion/ListaPlanes";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { CLASES_INPUT } from "../components/Campo";
import { PAGE_CONTAINER } from "../styles/layout";
import { mensajeDeError } from "../utils/formato";

/** Configuración de la oferta (permiso puede_gestionar_oferta): formación, cohorte y planes. */
export default function Configuracion() {
  const [cursos, setCursos] = useState([]);
  const [cursoId, setCursoId] = useState(null);
  const [ediciones, setEdiciones] = useState([]);
  const [edicionId, setEdicionId] = useState(null);
  const [planes, setPlanes] = useState([]);
  const [error, setError] = useState(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    ofertaApi
      .cursos()
      .then(({ data }) => {
        setCursos(data);
        setCursoId(data[0]?.id ?? null);
      })
      .catch((e) => setError(mensajeDeError(e)))
      .finally(() => setCargando(false));
  }, []);

  useEffect(() => {
    if (!cursoId) return;
    ofertaApi
      .ediciones(cursoId)
      .then(({ data }) => {
        setEdiciones(data);
        setEdicionId((actual) => (data.some((e) => e.id === actual) ? actual : data[0]?.id ?? null));
      })
      .catch((e) => setError(mensajeDeError(e)));
  }, [cursoId]);

  const cargarPlanes = useCallback(() => {
    if (!edicionId) return;
    ofertaApi
      .planes(edicionId)
      .then(({ data }) => {
        setPlanes(data);
        setError(null);
      })
      .catch((e) => setError(mensajeDeError(e)));
  }, [edicionId]);

  useEffect(() => {
    cargarPlanes();
  }, [cargarPlanes]);

  const curso = cursos.find((c) => c.id === cursoId);
  const edicion = ediciones.find((e) => e.id === edicionId);

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <h1 className="font-display font-bold text-3xl m-0">Configuración</h1>
          <div className="flex flex-wrap gap-3">
            {cursos.length > 1 && (
              <select aria-label="Formación" className={CLASES_INPUT} value={cursoId ?? ""} onChange={(e) => setCursoId(Number(e.target.value))}>
                {cursos.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
              </select>
            )}
            {ediciones.length > 0 && (
              <select aria-label="Cohorte" className={CLASES_INPUT} value={edicionId ?? ""} onChange={(e) => setEdicionId(Number(e.target.value))}>
                {ediciones.map((e) => <option key={e.id} value={e.id}>{e.nombre}</option>)}
              </select>
            )}
          </div>
        </div>
        {error && <p className="m-0 text-cochinilla" role="alert">{error}</p>}
        {cargando && <p className="m-0 text-tinta-suave">Cargando…</p>}
        <FormDatosEscuela />
        <FormTema />
        {curso && (
          <FormCurso key={curso.id} curso={curso} onGuardado={(c) => setCursos(cursos.map((x) => (x.id === c.id ? c : x)))} />
        )}
        {edicion && (
          <>
            <FormCohorte
              key={edicion.id}
              edicion={edicion}
              onGuardado={(e) =>
                // Si esta pasó a ser la destacada, las demás dejan de serlo.
                setEdiciones(ediciones.map((x) => (x.id === e.id ? e : e.destacada ? { ...x, destacada: false } : x)))
              }
            />
            <ListaPlanes planes={planes} edicionId={edicion.id} onCambio={cargarPlanes} />
          </>
        )}
        {curso && ediciones.length === 0 && (
          <p className="m-0 text-tinta-suave">Esta formación todavía no tiene cohortes.</p>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
