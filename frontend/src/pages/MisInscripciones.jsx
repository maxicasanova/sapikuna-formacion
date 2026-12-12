import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { inscripcionesApi } from "../api/inscripciones";
import Badge from "../components/Badge";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";
import { COLOR_ESTADO } from "../utils/estados";
import { formatoFecha, formatoMonto } from "../utils/formato";

export default function MisInscripciones() {
  const { usuario, cargando: cargandoSesion } = useAuth();
  const [estado, setEstado] = useState({ lista: [], cargando: true, error: null });

  useEffect(() => {
    if (cargandoSesion || !usuario) return;
    let activo = true;
    inscripcionesApi
      .mias()
      .then(({ data }) => activo && setEstado({ lista: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ lista: [], cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [usuario, cargandoSesion]);

  let contenido;
  if (cargandoSesion) contenido = <p className="text-tinta-suave">Cargando…</p>;
  else if (!usuario) contenido = <p><Link to="/ingresar?siguiente=/mis-inscripciones">Iniciá sesión</Link> para ver tus inscripciones.</p>;
  else if (estado.cargando) contenido = <p className="text-tinta-suave">Cargando…</p>;
  else if (estado.error) contenido = <p className="text-cochinilla">No pudimos cargar tus inscripciones.</p>;
  else if (!estado.lista.length) contenido = <p>Todavía no tenés inscripciones. <Link to="/">Ver la diplomatura</Link></p>;
  else
    contenido = (
      <ul className="m-0 p-0 list-none flex flex-col gap-3">
        {estado.lista.map((i) => (
          <li key={i.id} className="rounded-xl border border-arena-borde bg-white p-5 flex flex-col gap-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-col">
                <strong>{i.edicion.curso}</strong>
                <span className="text-sm text-tinta-suave">{i.edicion.nombre} · inicio {formatoFecha(i.edicion.fecha_inicio)} · {i.plan.nombre}</span>
              </div>
              <div className="flex items-center gap-4">
                <Badge color={COLOR_ESTADO[i.estado]}>{i.estado_display}</Badge>
                <Link to={`/inscripciones/${i.id}/resultado`} className="text-sm">Ver detalle</Link>
              </div>
            </div>
            {i.pagos.length > 0 && (
              <ul className="m-0 p-0 list-none text-sm divide-y divide-arena-borde border-t border-arena-borde">
                {i.pagos.map((p) => (
                  <li key={p.id} className="py-2 flex flex-wrap justify-between gap-2">
                    <span>
                      {p.concepto_display}{p.numero_cuota ? ` ${p.numero_cuota}` : ""} · {formatoMonto(p.monto, p.moneda)}
                      {p.vencimiento && <span className="text-tinta-suave"> · vence {formatoFecha(p.vencimiento)}</span>}
                    </span>
                    <span className="text-tinta-suave">{p.estado_display}</span>
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ul>
    );

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-10`}>
        <h1 className="font-display font-bold text-3xl mt-0 mb-6">Mis inscripciones</h1>
        {contenido}
      </div>
      <PiePagina />
    </div>
  );
}
