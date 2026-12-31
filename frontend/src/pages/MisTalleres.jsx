import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { talleresApi } from "../api/talleres";
import AvisoConfirmarEmail from "../components/AvisoConfirmarEmail";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import Ovillos from "../components/talleres/Ovillos";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";

/** Talleres a los que la alumna tiene acceso. */
export default function MisTalleres() {
  const { usuario, cargando: cargandoSesion } = useAuth();
  const [estado, setEstado] = useState({ talleres: null, cargando: true, error: null });

  useEffect(() => {
    if (!usuario) return undefined;
    let activo = true;
    talleresApi
      .mios()
      .then(({ data }) => activo && setEstado({ talleres: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ talleres: null, cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [usuario]);

  const { talleres, cargando, error } = estado;

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1 flex flex-col gap-6`}>
        <h1 className="font-display font-bold text-3xl m-0">Mis talleres</h1>
        <AvisoConfirmarEmail />
        {!cargandoSesion && !usuario && (
          <p>
            <Link to="/ingresar?siguiente=/mis-talleres">Iniciá sesión</Link> para ver tus talleres.
          </p>
        )}
        {usuario && cargando && <p className="text-tinta-suave">Cargando…</p>}
        {error && <p role="alert">No pudimos cargar tus talleres. Probá de nuevo en un rato.</p>}
        {talleres && talleres.length === 0 && (
          <p>
            Todavía no tenés talleres. <Link to="/talleres">Mirá los talleres disponibles</Link>.
          </p>
        )}
        {talleres && talleres.length > 0 && (
          <ul className="m-0 p-0 list-none grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {talleres.map((t) => (
              <li key={t.id} className="rounded-xl border border-arena-borde bg-white p-5 flex flex-col gap-2">
                <Ovillos nivel={t.nivel} />
                <h2 className="font-display font-semibold text-xl m-0">{t.nombre}</h2>
                {t.bajada && <p className="m-0 text-sm text-tinta-media">{t.bajada}</p>}
                <span className="text-sm text-tinta-suave">
                  {t.cantidad_clases} {t.cantidad_clases === 1 ? "clase" : "clases"}
                </span>
                <Link
                  to={`/mis-talleres/${t.slug}`}
                  className="mt-auto self-start px-4 min-h-[44px] inline-flex items-center rounded-lg bg-cochinilla text-white font-semibold no-underline hover:text-white"
                >
                  Entrar al taller
                </Link>
              </li>
            ))}
          </ul>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
