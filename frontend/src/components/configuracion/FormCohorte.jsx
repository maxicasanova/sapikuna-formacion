import { useState } from "react";
import { ofertaApi } from "../../api/oferta";
import { useGuardar } from "../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../Campo";
import { Pie } from "./FormCurso";
import Seccion from "./Seccion";

function aLocal(instante) {
  if (!instante) return "";
  const fecha = new Date(instante);
  const partes = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "America/Argentina/Buenos_Aires", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
  }).format(fecha);
  return partes.replace(" ", "T");
}

export default function FormCohorte({ edicion, onGuardado }) {
  const [datos, setDatos] = useState({
    nombre: edicion.nombre,
    fecha_inicio: edicion.fecha_inicio,
    fecha_fin: edicion.fecha_fin,
    sinCupo: edicion.cupo === null,
    cupo: edicion.cupo ?? "",
    inscripcion_abierta: edicion.inscripcion_abierta,
    cierre_inscripcion: aLocal(edicion.cierre_inscripcion),
    lugar_presencial: edicion.lugar_presencial,
    link_whatsapp: edicion.link_whatsapp ?? "",
    minutos_reserva_pago: edicion.minutos_reserva_pago,
    horas_reserva_lugar_ofrecido: edicion.horas_reserva_lugar_ofrecido,
  });
  const { enviando, errores, error, guardado, guardar } = useGuardar();
  const destacar = useGuardar();

  async function mostrarEnPortada() {
    const respuesta = await destacar.guardar(() => ofertaApi.destacarEdicion(edicion.id));
    if (respuesta) onGuardado(respuesta.data);
  }
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const { sinCupo, cierre_inscripcion, ...resto } = datos;
    const cuerpo = {
      ...resto,
      cupo: sinCupo ? null : Number(datos.cupo),
      // La hora que se carga es de Argentina.
      cierre_inscripcion: cierre_inscripcion ? `${cierre_inscripcion}:00-03:00` : null,
    };
    const respuesta = await guardar(() => ofertaApi.actualizarEdicion(edicion.id, cuerpo));
    if (respuesta) onGuardado(respuesta.data);
  }

  return (
    <Seccion
      titulo="Cohorte"
      descripcion={`Lugares ocupados ahora: ${edicion.lugares_ocupados}${edicion.cupo !== null ? ` de ${edicion.cupo}` : ""}.`}
      acciones={
        edicion.destacada ? (
          <span className="text-sm text-green-800">Es la que muestra la página principal</span>
        ) : (
          <div className="flex flex-col items-end gap-1">
            <button type="button" onClick={mostrarEnPortada} disabled={destacar.enviando} className="px-4 min-h-[40px] rounded-lg border border-arena-linea font-medium">
              Mostrar en la página principal
            </button>
            {destacar.error && <span className="text-sm text-cochinilla" role="alert">{destacar.error}</span>}
          </div>
        )
      }
    >
      <p className="m-0 text-sm text-tinta-suave break-all">
        Link para inscribirse (funciona con la formación publicada):{" "}
        <a className="text-cochinilla underline" href={`/inscripcion/${edicion.slug}`} target="_blank" rel="noreferrer">
          {`${window.location.origin}/inscripcion/${edicion.slug}`}
        </a>
      </p>
      <form onSubmit={enviar} className="flex flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Nombre de la cohorte" error={errores.nombre}>
            <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} required />
          </Campo>
          <Campo etiqueta="Lugar de los encuentros presenciales" error={errores.lugar_presencial}>
            <input className={CLASES_INPUT} value={datos.lugar_presencial} onChange={cambiar("lugar_presencial")} />
          </Campo>
          <Campo etiqueta="Link del grupo de WhatsApp (solo lo ven las inscriptas confirmadas)" error={errores.link_whatsapp}>
            <input type="url" className={CLASES_INPUT} value={datos.link_whatsapp} onChange={cambiar("link_whatsapp")} placeholder="https://chat.whatsapp.com/…" />
          </Campo>
          <div className="hidden sm:block" />
          <Campo etiqueta="Empieza" error={errores.fecha_inicio}>
            <input type="date" className={CLASES_INPUT} value={datos.fecha_inicio} onChange={cambiar("fecha_inicio")} required />
          </Campo>
          <Campo etiqueta="Termina" error={errores.fecha_fin}>
            <input type="date" className={CLASES_INPUT} value={datos.fecha_fin} onChange={cambiar("fecha_fin")} required />
          </Campo>
        </div>
        <div className="flex flex-wrap items-end gap-4">
          <label className="flex items-center gap-2 text-sm min-h-[44px]">
            <input type="checkbox" checked={datos.sinCupo} onChange={cambiar("sinCupo")} />
            Sin límite de lugares
          </label>
          {!datos.sinCupo && (
            <Campo etiqueta="Cupo" error={errores.cupo}>
              <input type="number" min="1" className={`${CLASES_INPUT} w-32`} value={datos.cupo} onChange={cambiar("cupo")} required />
            </Campo>
          )}
        </div>
        <div className="flex flex-wrap items-end gap-4">
          <label className="flex items-center gap-2 text-sm min-h-[44px]">
            <input type="checkbox" checked={datos.inscripcion_abierta} onChange={cambiar("inscripcion_abierta")} />
            Inscripción abierta
          </label>
          <Campo etiqueta="Cierre automático de la inscripción (opcional, hora de Argentina)" error={errores.cierre_inscripcion}>
            <input type="datetime-local" className={CLASES_INPUT} value={datos.cierre_inscripcion} onChange={cambiar("cierre_inscripcion")} />
          </Campo>
        </div>
        <details className="text-sm">
          <summary className="cursor-pointer text-tinta-suave">Reservas de lugar</summary>
          <div className="grid gap-4 sm:grid-cols-2 mt-3">
            <Campo etiqueta="Minutos para pagar al inscribirse" error={errores.minutos_reserva_pago}>
              <input type="number" min="1" className={CLASES_INPUT} value={datos.minutos_reserva_pago} onChange={cambiar("minutos_reserva_pago")} />
            </Campo>
            <Campo etiqueta="Horas para pagar un lugar ofrecido" error={errores.horas_reserva_lugar_ofrecido}>
              <input type="number" min="1" className={CLASES_INPUT} value={datos.horas_reserva_lugar_ofrecido} onChange={cambiar("horas_reserva_lugar_ofrecido")} />
            </Campo>
          </div>
        </details>
        <Pie enviando={enviando} error={error} guardado={guardado} />
      </form>
    </Seccion>
  );
}
