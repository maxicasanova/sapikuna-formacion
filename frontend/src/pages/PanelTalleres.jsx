import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { talleresEscuelaApi } from "../api/talleres";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import Seccion from "../components/configuracion/Seccion";
import ClasesTaller from "../components/talleres/panel/ClasesTaller";
import FormTaller from "../components/talleres/panel/FormTaller";
import MaterialesTaller from "../components/talleres/panel/MaterialesTaller";
import PacksTalleres from "../components/talleres/panel/PacksTalleres";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";
import { formatoMonto, mensajeDeError } from "../utils/formato";

/** Contenido de los talleres asincrónicos (puede_gestionar_talleres). */
export default function PanelTalleres() {
  const { usuario } = useAuth();
  const [talleres, setTalleres] = useState([]);
  const [packs, setPacks] = useState([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);
  const [elegido, setElegido] = useState(null); // id | "nuevo" | null
  const [lecciones, setLecciones] = useState([]);
  const [materiales, setMateriales] = useState([]);

  const cargar = useCallback(async () => {
    try {
      const [t, p] = await Promise.all([talleresEscuelaApi.listar(), talleresEscuelaApi.packs()]);
      setTalleres(t.data);
      setPacks(p.data);
      setError(null);
    } catch (e) {
      setError(mensajeDeError(e, "No pudimos cargar los talleres."));
    } finally {
      setCargando(false);
    }
  }, []);

  const cargarContenido = useCallback(async (id) => {
    try {
      const [l, m] = await Promise.all([talleresEscuelaApi.lecciones(id), talleresEscuelaApi.materiales(id)]);
      setLecciones(l.data);
      setMateriales(m.data);
    } catch (e) {
      setError(mensajeDeError(e, "No pudimos cargar las clases del taller."));
    }
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  useEffect(() => {
    if (typeof elegido === "number") cargarContenido(elegido);
    else {
      setLecciones([]);
      setMateriales([]);
    }
  }, [elegido, cargarContenido]);

  const taller = typeof elegido === "number" ? talleres.find((t) => t.id === elegido) : null;

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display font-bold text-3xl m-0">Talleres a tu ritmo</h1>
            <p className="m-0 mt-1 text-sm text-tinta-suave">
              Talleres grabados que se venden sueltos o en packs. El catálogo público está en <Link to="/talleres">/talleres</Link>.
            </p>
          </div>
          {usuario?.permisos?.puede_ver_inscripciones && (
            <Link to="/panel/talleres/solicitudes" className="text-sm font-medium">Pedidos y accesos →</Link>
          )}
        </div>
        {cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && <p className="text-cochinilla" role="alert">{error}</p>}

        <Seccion
          titulo="Talleres"
          acciones={
            <button type="button" onClick={() => setElegido("nuevo")} className="px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">
              Nuevo taller
            </button>
          }
        >
          {!cargando && talleres.length === 0 && <p className="m-0 text-sm text-tinta-suave">Todavía no hay talleres.</p>}
          <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
            {talleres.map((t) => (
              <li key={t.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                <span>
                  <strong>{t.nombre}</strong> {!t.publicado && <span className="text-xs text-tinta-suave">(sin publicar)</span>}
                  <span className="block text-sm text-tinta-suave">
                    {t.cantidad_clases} {t.cantidad_clases === 1 ? "clase" : "clases"} · {t.cantidad_accesos}{" "}
                    {t.cantidad_accesos === 1 ? "alumna" : "alumnas"} · {t.precio ? formatoMonto(t.precio, t.moneda) : "sin precio"}
                  </span>
                </span>
                <button type="button" onClick={() => setElegido(t.id)} className="underline text-sm" aria-label={`Editar ${t.nombre}`}>
                  Editar
                </button>
              </li>
            ))}
          </ul>
        </Seccion>

        {elegido === "nuevo" && (
          <Seccion titulo="Nuevo taller" acciones={<button type="button" onClick={() => setElegido(null)} className="underline text-sm">Cerrar</button>}>
            <FormTaller
              taller={null}
              onGuardado={(nuevo) => {
                cargar();
                setElegido(nuevo.id);
              }}
            />
          </Seccion>
        )}

        {taller && (
          <>
            <Seccion titulo={taller.nombre} acciones={<button type="button" onClick={() => setElegido(null)} className="underline text-sm">Cerrar</button>}>
              <FormTaller taller={taller} onGuardado={() => cargar()} />
            </Seccion>
            <Seccion titulo="Clases" descripcion="Cada clase es un video de YouTube. Las alumnas con acceso las ven dentro de la plataforma.">
              <ClasesTaller
                taller={taller}
                lecciones={lecciones}
                onCambio={() => {
                  cargarContenido(taller.id);
                  cargar();
                }}
              />
            </Seccion>
            <Seccion titulo="Material" descripcion="PDFs y links. Solo los ven las alumnas con acceso.">
              <MaterialesTaller taller={taller} lecciones={lecciones} materiales={materiales} onCambio={() => cargarContenido(taller.id)} />
            </Seccion>
          </>
        )}

        <Seccion titulo="Packs" descripcion="Varios talleres juntos a un precio que ponés vos.">
          <PacksTalleres packs={packs} talleres={talleres} onCambio={cargar} />
        </Seccion>
      </main>
      <PiePagina />
    </div>
  );
}
