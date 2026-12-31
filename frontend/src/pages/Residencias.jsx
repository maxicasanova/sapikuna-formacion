import { useEffect, useState } from "react";
import { publicoApi } from "../api/publico";
import Encabezado from "../components/Encabezado";
import FormularioInteresada from "../components/FormularioInteresada";
import PiePagina from "../components/PiePagina";
import { ESCUELA } from "../config/sitio";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";

function Residencia({ residencia }) {
  const [abierto, setAbierto] = useState(false);
  return (
    <li className="rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-3">
      <h2 className="font-display font-semibold text-2xl m-0">{residencia.nombre}</h2>
      <p className="m-0 text-sm text-tinta-suave">
        {[residencia.fecha || "Fecha a confirmar", residencia.lugar].filter(Boolean).join(" · ")}
      </p>
      {residencia.descripcion && <p className="m-0 text-tinta-media leading-relaxed whitespace-pre-line">{residencia.descripcion}</p>}
      {abierto ? (
        <FormularioInteresada titulo={`Me interesa: ${residencia.nombre}`} residencia={residencia} enfocar />
      ) : (
        <button type="button" onClick={() => setAbierto(true)} aria-label={`Me interesa: ${residencia.nombre}`} className={`${CLASES_BOTON_PRINCIPAL} self-start`}>
          Me interesa
        </button>
      )}
    </li>
  );
}

/** Residencias y especializaciones publicadas: se deja el email para recibir la información. */
export default function Residencias() {
  const [estado, setEstado] = useState({ lista: null, error: false });

  useEffect(() => {
    let activo = true;
    publicoApi
      .residencias(ESCUELA)
      .then(({ data }) => activo && setEstado({ lista: data, error: false }))
      .catch(() => activo && setEstado({ lista: null, error: true }));
    return () => {
      activo = false;
    };
  }, []);

  const { lista, error } = estado;
  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} w-full py-10 flex-1 flex flex-col gap-8`}>
        <div>
          <h1 className="font-display font-bold text-4xl m-0">Residencias y especializaciones</h1>
          <p className="text-tinta-media mt-2 mb-0 max-w-2xl">
            Si alguna te interesa, dejanos tu email y te escribimos cuando estén la fecha y los detalles. Anotarte no te
            compromete ni reserva un lugar.
          </p>
        </div>
        {!lista && !error && <p className="m-0 text-tinta-suave">Cargando…</p>}
        {error && <p className="m-0 text-cochinilla" role="alert">No pudimos cargar las residencias. Probá de nuevo en un rato.</p>}
        {lista?.length === 0 && <p className="m-0 text-tinta-suave">Pronto vas a ver las próximas residencias acá.</p>}
        {lista?.length > 0 && (
          <ul className="m-0 p-0 list-none flex flex-col gap-5 max-w-3xl">
            {lista.map((r) => <Residencia key={r.id} residencia={r} />)}
          </ul>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
