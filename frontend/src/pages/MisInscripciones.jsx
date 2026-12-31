import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { inscripcionesApi } from "../api/inscripciones";
import AvisoConfirmarEmail from "../components/AvisoConfirmarEmail";
import Badge from "../components/Badge";
import CuotaAlumna from "../components/CuotaAlumna";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { PAGE_CONTAINER } from "../styles/layout";
import { COLOR_ESTADO } from "../utils/estados";
import { formatoFecha } from "../utils/formato";

export default function MisInscripciones() {
  const { usuario, cargando: cargandoSesion } = useAuth();
  const [estado, setEstado] = useState({ lista: [], cargando: true, error: null });
  // Vuelta de Mercado Pago después de pagar una cuota (la confirma el webhook).
  const [params] = useSearchParams();
  const volvioDePagar = params.has("pago");

  const usuarioId = usuario?.id;
  useEffect(() => {
    if (cargandoSesion || !usuarioId) return;
    let activo = true;
    inscripcionesApi
      .mias()
      .then(({ data }) => activo && setEstado({ lista: data, cargando: false, error: null }))
      .catch((error) => activo && setEstado({ lista: [], cargando: false, error }));
    return () => {
      activo = false;
    };
  }, [usuarioId, cargandoSesion]);

  let contenido;
  if (cargandoSesion) contenido = <p className="text-tinta-suave">Cargando…</p>;
  else if (!usuario) contenido = <p><Link to="/ingresar?siguiente=/mis-inscripciones">Iniciá sesión</Link> para ver tus inscripciones.</p>;
  else if (estado.cargando) contenido = <p className="text-tinta-suave">Cargando…</p>;
  else if (estado.error) contenido = <p className="text-cochinilla">No pudimos cargar tus inscripciones.</p>;
  else if (!estado.lista.length) contenido = <p>Todavía no tenés inscripciones. <Link to="/">Volver al inicio</Link></p>;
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
                {i.estado === "confirmada" ? (
                  <Link to={`/mi-formacion/${i.edicion.id}`} className="text-sm font-semibold">Ir a Mi formación</Link>
                ) : (
                  <Link to={`/inscripciones/${i.id}/resultado`} className="text-sm">Ver detalle</Link>
                )}
              </div>
            </div>
            {i.pagos.length > 0 && (
              <ul className="m-0 p-0 list-none text-sm divide-y divide-arena-borde border-t border-arena-borde">
                {i.pagos.map((p) => (
                  <CuotaAlumna
                    key={p.id}
                    pago={p}
                    // Solo cuotas de una inscripción confirmada; el primer pago se
                    // paga desde la inscripción (tiene su propia reserva).
                    puedePagar={i.estado === "confirmada" && p.concepto === "cuota"}
                  />
                ))}
              </ul>
            )}
          </li>
        ))}
      </ul>
    );

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-10`}>
        <h1 className="font-display font-bold text-3xl mt-0 mb-6">Mis inscripciones</h1>
        <AvisoConfirmarEmail />
        {volvioDePagar && (
          <p className="rounded-lg bg-arena px-4 py-3 text-sm mb-6" role="status">
            Si completaste el pago, la cuota se marca como paga apenas Mercado Pago la acredite (suele tardar unos segundos; te llega un email). No hace falta pagar de nuevo.
          </p>
        )}
        {contenido}
      </div>
      <PiePagina />
    </div>
  );
}
