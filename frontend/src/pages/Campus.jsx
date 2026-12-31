import { useCallback, useEffect, useState } from "react";
import { campusEscuelaApi } from "../api/campus";
import FormClase from "../components/campus/FormClase";
import ModuloMaterial from "../components/campus/ModuloMaterial";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import Seccion from "../components/configuracion/Seccion";
import { CLASES_INPUT } from "../components/Campo";
import { CLASES_ACCION, PAGE_CONTAINER } from "../styles/layout";
import { diaYHora, mensajeDeError } from "../utils/formato";

/** Gestión de "Mi formación" (permiso puede_gestionar_campus): clases, módulos y material. */
export default function Campus() {
  const [ediciones, setEdiciones] = useState([]);
  const [edicionId, setEdicionId] = useState(null);
  const [clases, setClases] = useState([]);
  const [modulos, setModulos] = useState([]);
  const [materiales, setMateriales] = useState([]);
  const [editando, setEditando] = useState(null); // {clase} | {nueva: true}
  const [nuevoModulo, setNuevoModulo] = useState("");
  const [error, setError] = useState(null);

  useEffect(() => {
    campusEscuelaApi
      .ediciones()
      .then(({ data }) => {
        setEdiciones(data);
        // Arranca en la cohorte en curso o la próxima; si no hay, la más reciente.
        const hoy = new Date().toISOString().slice(0, 10);
        const vigentes = data.filter((e) => e.fecha_fin >= hoy).sort((a, b) => a.fecha_inicio.localeCompare(b.fecha_inicio));
        setEdicionId((vigentes[0] ?? data[0])?.id ?? null);
      })
      .catch((e) => setError(mensajeDeError(e, "No pudimos cargar las cohortes.")));
  }, []);

  const edicion = ediciones.find((e) => e.id === edicionId) ?? null;

  const cargar = useCallback(async () => {
    if (!edicion) return;
    try {
      const [c, m, mat] = await Promise.all([
        campusEscuelaApi.clases(edicion.id),
        campusEscuelaApi.modulos(edicion.id),
        campusEscuelaApi.materiales(edicion.id),
      ]);
      setClases(c.data);
      setModulos(m.data);
      setMateriales(mat.data);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e));
    }
  }, [edicion]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  function setEditandoCohorte(id) {
    setEditando(null);
    setClases([]);
    setModulos([]);
    setMateriales([]);
    setEdicionId(id);
  }

  async function agregarModulo(e) {
    e.preventDefault();
    try {
      await campusEscuelaApi.crearModulo({ edicion: edicion.id, titulo: nuevoModulo, orden: modulos.length + 1 });
      setNuevoModulo("");
      cargar();
    } catch (err) {
      setError(mensajeDeError(err));
    }
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6 flex-1`}>
        <div>
          <h1 className="font-display font-bold text-3xl m-0">Clases y material</h1>
        </div>
        {ediciones.length > 0 && (
          <label className="flex flex-col gap-1.5 text-sm font-medium max-w-md">
            Cohorte
            <select className={CLASES_INPUT} value={edicionId ?? ""} onChange={(e) => setEditandoCohorte(Number(e.target.value))}>
              {ediciones.map((e) => (
                <option key={e.id} value={e.id}>{e.curso} · {e.nombre}</option>
              ))}
            </select>
          </label>
        )}
        {error && <p className="m-0 text-cochinilla" role="alert">{error}</p>}

        <Seccion
          titulo="Calendario de clases"
          descripcion="Si cambiás el día o la hora de una clase, o la suspendés, les avisamos por email a las inscriptas."
          acciones={
            <button type="button" onClick={() => setEditando({ nueva: true })} disabled={!edicion} className="px-4 min-h-11 sm:min-h-[40px] rounded-lg border border-arena-linea font-medium">
              + Nueva clase
            </button>
          }
        >
          {clases.length === 0 ? (
            <p className="m-0 text-sm text-tinta-suave">Todavía no hay clases.</p>
          ) : (
            <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
              {clases.map((c) => (
                <li key={c.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-col">
                    <span className="text-sm text-tinta-suave first-letter:uppercase">
                      {diaYHora(c.inicio)} · {c.tipo === "presencial" ? "Presencial" : "Virtual"}
                    </span>
                    <strong className={c.cancelada ? "line-through" : ""}>{c.titulo}</strong>
                  </div>
                  <div className="flex items-center gap-3 text-sm">
                    {c.cancelada && <span className="text-red-700">Suspendida</span>}
                    {c.link_grabacion && <span className="text-tinta-suave">Con grabación</span>}
                    <button type="button" onClick={() => setEditando({ clase: c })} className={`${CLASES_ACCION} text-cochinilla underline`}>Editar</button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Seccion>

        <Seccion titulo="Módulos y material" descripcion="Links de Google Drive u otros. Cada módulo puede habilitarse desde una fecha.">
          <div className="flex flex-col gap-4">
            {modulos.map((m) => (
              <ModuloMaterial key={m.id} modulo={m} materiales={materiales.filter((mat) => mat.modulo === m.id)} onCambio={cargar} />
            ))}
          </div>
          <form onSubmit={agregarModulo} className="flex flex-wrap gap-3 items-end">
            <input
              aria-label="Nombre del módulo nuevo"
              className={`${CLASES_INPUT} flex-[1_1_260px]`}
              placeholder="Ej.: Cátedra A — Taller proyectual"
              value={nuevoModulo}
              onChange={(e) => setNuevoModulo(e.target.value)}
              required
            />
            <button type="submit" disabled={!edicion} className="px-4 min-h-[44px] rounded-lg border border-arena-linea font-medium">+ Agregar módulo</button>
          </form>
        </Seccion>
      </main>
      {editando && edicion && (
        <FormClase
          key={editando.clase?.id ?? "nueva"}
          clase={editando.clase ?? null}
          edicionId={edicion.id}
          modulos={modulos}
          onCerrar={() => setEditando(null)}
          onGuardado={(c) => {
            // Una clase nueva cierra el formulario; una editada queda abierta para ver el aviso.
            setEditando(editando.nueva ? null : { clase: c });
            cargar();
          }}
        />
      )}
      <PiePagina />
    </div>
  );
}
