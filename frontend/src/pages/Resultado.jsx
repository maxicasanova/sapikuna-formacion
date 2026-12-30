import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { inscripcionesApi } from "../api/inscripciones";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { useInscripcionConEspera } from "../hooks/useInscripcionConEspera";
import { CLASES_BOTON_PRINCIPAL, CLASES_BOTON_SECUNDARIO } from "../styles/botones";
import { navegarAfuera } from "../utils/navegacion";
import { PAGE_CONTAINER } from "../styles/layout";
import { formatoFecha, formatoFechaHora, formatoMonto, mensajeDeError } from "../utils/formato";

function Fila({ etiqueta, children }) {
  return (
    <div className="flex justify-between gap-4 py-3 border-b border-arena-borde last:border-0 text-sm">
      <span className="text-tinta-suave">{etiqueta}</span>
      <strong className="text-right">{children}</strong>
    </div>
  );
}

function Confirmada({ inscripcion, usuario }) {
  const aprobados = inscripcion.pagos.filter((p) => p.estado === "aprobado");
  const ultimo = aprobados[aprobados.length - 1];
  const proxima = inscripcion.pagos
    .filter((p) => p.estado === "pendiente" && p.vencimiento)
    .sort((a, b) => a.vencimiento.localeCompare(b.vencimiento))[0];
  return (
    <>
      <div className="text-center">
        <span className="inline-flex w-14 h-14 rounded-full bg-cochinilla-suave text-cochinilla items-center justify-center text-2xl" aria-hidden="true">✓</span>
        <h1 className="font-display font-bold text-3xl md:text-4xl mt-4 mb-2">¡Ya tenés tu lugar!</h1>
        <p className="text-tinta-media max-w-xl mx-auto">
          Recibimos tu pago y confirmamos tu inscripción a {inscripcion.edicion.curso}, {inscripcion.edicion.nombre.toLowerCase()}.
          Te mandamos los detalles a {usuario?.email}.
        </p>
      </div>
      <div className="mt-8 rounded-xl border border-arena-borde bg-white px-6">
        <Fila etiqueta="Plan">{inscripcion.plan.nombre}</Fila>
        {ultimo && (
          <Fila etiqueta="Pagado">
            {formatoMonto(ultimo.monto, ultimo.moneda)} ({ultimo.concepto_display.toLowerCase()})
          </Fila>
        )}
        {proxima && (
          <Fila etiqueta="Próxima cuota">
            {formatoFecha(proxima.vencimiento)} · {formatoMonto(proxima.monto, proxima.moneda)}
          </Fila>
        )}
        {ultimo?.mp_payment_id && <Fila etiqueta="N.º de operación">{ultimo.mp_payment_id}</Fila>}
      </div>
      <div className="mt-8">
        <h2 className="font-display font-semibold text-xl">Qué sigue</h2>
        <ol className="pl-5 text-tinta-media leading-relaxed space-y-1">
          <li>Antes del inicio te enviamos el calendario de encuentros presenciales y clases virtuales.</li>
          <li>Las cuotas se pagan desde "Mis inscripciones"; te avisamos por email antes de cada vencimiento.</li>
          <li>Si tenés dudas, escribinos o respondé el email de confirmación.</li>
        </ol>
      </div>
      <div className="mt-8 flex gap-3 flex-wrap">
        <Link to="/" className={CLASES_BOTON_SECUNDARIO}>Volver al inicio</Link>
      </div>
    </>
  );
}

function Pendiente({ inscripcion, esperaAgotada, onReintentar, reintentando, errorReintento }) {
  const rechazado = inscripcion.pagos.some((p) => p.estado === "rechazado");
  // Sin link de Mercado Pago nadie pudo pagar todavía: no hay nada que confirmar.
  const sinLink = !rechazado && !inscripcion.checkout_url;
  return (
    <div className="text-center">
      <h1 className="font-display font-bold text-3xl mt-2 mb-3">
        {rechazado ? "El pago no se acreditó" : sinLink ? "Falta pagar tu inscripción" : esperaAgotada ? "Todavía no recibimos la confirmación" : "Estamos confirmando tu pago…"}
      </h1>
      <p className="text-tinta-media max-w-xl mx-auto">
        {rechazado
          ? "Mercado Pago rechazó el pago. Podés intentarlo de nuevo con otro medio mientras tu lugar siga reservado."
          : sinLink
          ? "Tu inscripción quedó registrada, pero no pudimos abrir Mercado Pago. Todavía no se cobró nada: probá de nuevo."
          : esperaAgotada
            ? "A veces Mercado Pago tarda unos minutos. Si ya pagaste, no vuelvas a pagar: te avisamos por email apenas se acredite. Si todavía no pagaste, podés hacerlo ahora."
            : "Esto tarda unos segundos. No cierres esta página."}
      </p>
      {inscripcion.reserva_vence_en && (
        <p className="text-sm text-tinta-suave">
          Tu lugar está reservado hasta el {formatoFechaHora(inscripcion.reserva_vence_en)} (hora de Argentina).
        </p>
      )}
      {(rechazado || sinLink || esperaAgotada) && (
        <div className="mt-6 flex flex-col items-center gap-3">
          <button type="button" className={CLASES_BOTON_PRINCIPAL} onClick={onReintentar} disabled={reintentando}>
            {reintentando ? "Un momento…" : rechazado || sinLink ? "Intentar de nuevo" : "Todavía no pagué: ir a pagar"}
          </button>
          {errorReintento && <p className="text-sm text-cochinilla" role="alert">{errorReintento}</p>}
        </div>
      )}
    </div>
  );
}

const MENSAJES = {
  lista_espera: [
    "Quedaste en lista de espera",
    "El cupo está completo. Si se libera un lugar te escribimos con el link para pagar; no tenés que hacer nada más.",
  ],
  vencida: [
    "Tu reserva venció",
    "No se acreditó el pago a tiempo y el lugar se liberó. Si todavía hay lugar, podés volver a inscribirte.",
  ],
  cancelada: ["Esta inscripción fue cancelada", "Si creés que es un error, escribinos y lo revisamos."],
};

export default function Resultado() {
  const { id } = useParams();
  const { usuario, cargando: cargandoSesion } = useAuth();
  const { inscripcion, cargando, error, esperaAgotada } = useInscripcionConEspera(id);
  const [reintentando, setReintentando] = useState(false);
  const [errorReintento, setErrorReintento] = useState(null);

  async function reintentar() {
    setReintentando(true);
    setErrorReintento(null);
    try {
      const { data } = await inscripcionesApi.reintentarPago(id);
      if (data.checkout_url) {
        navegarAfuera(data.checkout_url);
        return;
      }
      setErrorReintento("No pudimos generar el link de pago. Probá de nuevo en un rato.");
    } catch (e) {
      setErrorReintento(mensajeDeError(e));
    } finally {
      setReintentando(false);
    }
  }

  let contenido;
  if (cargandoSesion || cargando) {
    contenido = <p className="text-tinta-suave text-center">Cargando…</p>;
  } else if (!usuario) {
    contenido = (
      <p className="text-center">
        <Link to={`/ingresar?siguiente=/inscripciones/${id}/resultado`}>Iniciá sesión</Link> para ver tu inscripción.
      </p>
    );
  } else if (!inscripcion) {
    // Solo si nunca se pudo cargar; un error de red posterior no reemplaza lo ya mostrado.
    contenido = error?.response?.status === 404 || !error
      ? <p className="text-center">No encontramos esta inscripción. <Link to="/mis-inscripciones">Ver mis inscripciones</Link></p>
      : <p className="text-center">No pudimos conectarnos. Revisá tu conexión y recargá la página.</p>;
  } else if (inscripcion.estado === "confirmada") {
    contenido = <Confirmada inscripcion={inscripcion} usuario={usuario} />;
  } else if (inscripcion.estado === "pendiente_pago") {
    contenido = (
      <Pendiente
        inscripcion={inscripcion}
        esperaAgotada={esperaAgotada}
        onReintentar={reintentar}
        reintentando={reintentando}
        errorReintento={errorReintento}
      />
    );
  } else {
    const [titulo, texto] = MENSAJES[inscripcion.estado];
    contenido = (
      <div className="text-center">
        <h1 className="font-display font-bold text-3xl mt-2 mb-3">{titulo}</h1>
        <p className="text-tinta-media max-w-xl mx-auto">{texto}</p>
        <Link to="/" className={`${CLASES_BOTON_SECUNDARIO} mt-6`}>Volver al inicio</Link>
      </div>
    );
  }

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-12`}>
        <div className="max-w-2xl mx-auto">{contenido}</div>
      </div>
      <PiePagina />
    </div>
  );
}
