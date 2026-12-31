import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { residenciasApi } from "../api/residencias";
import FormResidencia from "../components/configuracion/FormResidencia";
import Seccion from "../components/configuracion/Seccion";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { useRefrescarSitio } from "../context/SitioContext";
import { PAGE_CONTAINER } from "../styles/layout";
import { mensajeDeError } from "../utils/formato";

/** Residencias y especializaciones (permiso puede_gestionar_oferta). */
export default function PanelResidencias() {
  const { usuario } = useAuth();
  const refrescarSitio = useRefrescarSitio();
  const [lista, setLista] = useState(null);
  const [error, setError] = useState(null);
  const [creando, setCreando] = useState(false);

  useEffect(() => {
    residenciasApi.listar().then(({ data }) => setLista(data)).catch((e) => setError(mensajeDeError(e)));
  }, []);

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} w-full py-8 flex flex-col gap-6 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display font-bold text-3xl m-0">Residencias y especializaciones</h1>
            <p className="m-0 mt-1 text-sm text-tinta-suave max-w-2xl">
              Publicalas aunque la fecha esté a confirmar: la gente deja su email y después le avisás.{" "}
              <Link to="/residencias">Ver la página</Link>
              {usuario?.permisos?.puede_ver_inscripciones && (
                <>
                  {" · "}
                  <Link to="/panel/interesadas">Ver quién se anotó</Link>
                </>
              )}
            </p>
          </div>
          {lista && !creando && (
            <button type="button" onClick={() => setCreando(true)} className="px-4 min-h-[44px] rounded-lg border border-arena-linea font-medium">
              + Nueva residencia
            </button>
          )}
        </div>
        {error && <p className="m-0 text-cochinilla" role="alert">{error}</p>}
        {!lista && !error && <p className="m-0 text-tinta-suave">Cargando…</p>}
        {creando && (
          <Seccion titulo="Nueva residencia">
            <FormResidencia
              onGuardada={(nueva) => {
                setLista((actual) => [...actual, nueva]);
                setCreando(false);
                refrescarSitio();
              }}
            />
            <button type="button" onClick={() => setCreando(false)} className="self-start min-h-[44px] underline text-sm">Cancelar</button>
          </Seccion>
        )}
        {lista?.length === 0 && !creando && <p className="m-0 text-tinta-suave">Todavía no cargaste ninguna.</p>}
        {lista?.map((r) => (
          <Seccion key={r.id} titulo={r.nombre} descripcion={r.visible ? "Se ve en la página." : "Oculta: no se ve en la página."}>
            <FormResidencia
              residencia={r}
              onGuardada={(g) => {
                setLista((actual) => actual.map((x) => (x.id === g.id ? g : x)));
                refrescarSitio();
              }}
              onBorrada={(id) => {
                setLista((actual) => actual.filter((x) => x.id !== id));
                refrescarSitio();
              }}
            />
          </Seccion>
        ))}
      </main>
      <PiePagina />
    </div>
  );
}
