import { useState } from "react";
import { campusEscuelaApi } from "../../api/campus";
import { useGuardar } from "../../hooks/useGuardar";
import { aInputLocal, desdeInputLocal } from "../../utils/formato";
import Campo, { CLASES_INPUT } from "../Campo";
import { Pie } from "../configuracion/FormCurso";
import Modal, { ModalHeader } from "../Modal";

/** Alta o edición de una clase. Al cambiar día, hora, modalidad, lugar o al
 * suspenderla se avisa por email a las inscriptas (se puede destildar). */
export default function FormClase({ clase, edicionId, modulos, onCerrar, onGuardado }) {
  const [datos, setDatos] = useState({
    tipo: clase?.tipo ?? "virtual",
    titulo: clase?.titulo ?? "",
    descripcion: clase?.descripcion ?? "",
    modulo: clase?.modulo ?? "",
    inicio: aInputLocal(clase?.inicio),
    duracion_minutos: clase?.duracion_minutos ?? 120,
    lugar: clase?.lugar ?? "",
    link_reunion: clase?.link_reunion ?? "",
    link_grabacion: clase?.link_grabacion ?? "",
  });
  const [avisar, setAvisar] = useState(!!clase);
  const { enviando, errores, error, guardado, guardar } = useGuardar();
  const [resultado, setResultado] = useState(null); // {enviados, avisar}
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const cuerpo = { ...datos, modulo: datos.modulo || null, inicio: desdeInputLocal(datos.inicio), edicion: edicionId };
    const respuesta = await guardar(() =>
      clase ? campusEscuelaApi.actualizarClase(clase.id, cuerpo, avisar) : campusEscuelaApi.crearClase(cuerpo)
    );
    if (respuesta) {
      setResultado(clase ? { enviados: respuesta.data.avisos_enviados ?? 0, avisar } : null);
      onGuardado(respuesta.data);
    }
  }

  async function suspender(cancelada) {
    const respuesta = await guardar(() => campusEscuelaApi.actualizarClase(clase.id, { cancelada }, avisar));
    if (respuesta) {
      setResultado({ enviados: respuesta.data.avisos_enviados ?? 0, avisar });
      onGuardado(respuesta.data);
    }
  }

  return (
    <Modal onClose={onCerrar} size="lg" dataTestId="form-clase">
      <ModalHeader>
        <strong className="text-lg">{clase ? "Editar clase" : "Nueva clase"}</strong>
        <button type="button" onClick={onCerrar} aria-label="Cerrar" className="text-2xl leading-none text-tinta-suave">×</button>
      </ModalHeader>
      <form onSubmit={enviar} className="px-5 py-4 overflow-y-auto flex flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Título" error={errores.titulo}>
            <input className={CLASES_INPUT} value={datos.titulo} onChange={cambiar("titulo")} required />
          </Campo>
          <Campo etiqueta="Modalidad" error={errores.tipo}>
            <select className={CLASES_INPUT} value={datos.tipo} onChange={cambiar("tipo")}>
              <option value="virtual">Clase virtual</option>
              <option value="presencial">Encuentro presencial</option>
            </select>
          </Campo>
          <Campo etiqueta="Día y hora (hora de Argentina)" error={errores.inicio}>
            <input type="datetime-local" className={CLASES_INPUT} value={datos.inicio} onChange={cambiar("inicio")} required />
          </Campo>
          <Campo etiqueta="Duración (minutos)" error={errores.duracion_minutos}>
            <input type="number" min="1" className={CLASES_INPUT} value={datos.duracion_minutos} onChange={cambiar("duracion_minutos")} />
          </Campo>
          {datos.tipo === "presencial" ? (
            <Campo etiqueta="Lugar" error={errores.lugar}>
              <input className={CLASES_INPUT} value={datos.lugar} onChange={cambiar("lugar")} />
            </Campo>
          ) : (
            <Campo etiqueta="Link de la reunión (Meet)" error={errores.link_reunion}>
              <input type="url" className={CLASES_INPUT} value={datos.link_reunion} onChange={cambiar("link_reunion")} placeholder="https://meet.google.com/…" />
            </Campo>
          )}
          <Campo etiqueta="Módulo (opcional)" error={errores.modulo}>
            <select className={CLASES_INPUT} value={datos.modulo ?? ""} onChange={cambiar("modulo")}>
              <option value="">Sin módulo</option>
              {modulos.map((m) => <option key={m.id} value={m.id}>{m.titulo}</option>)}
            </select>
          </Campo>
          <Campo etiqueta="Link de la grabación (cuando esté)" error={errores.link_grabacion}>
            <input type="url" className={CLASES_INPUT} value={datos.link_grabacion} onChange={cambiar("link_grabacion")} placeholder="https://drive.google.com/…" />
          </Campo>
        </div>
        <Campo etiqueta="Descripción (opcional)" error={errores.descripcion}>
          <textarea className={`${CLASES_INPUT} min-h-[72px]`} value={datos.descripcion} onChange={cambiar("descripcion")} />
        </Campo>
        {clase && (
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={avisar} onChange={(e) => setAvisar(e.target.checked)} />
            Avisar por email a las inscriptas si cambia el día, la hora, la modalidad o el lugar, o si se suspende
          </label>
        )}
        {resultado !== null && guardado && (
          <p className="m-0 text-sm text-green-700" role="status">
            {!resultado.avisar
              ? "Guardado, sin avisar a las inscriptas."
              : resultado.enviados
                ? `Guardado. Avisamos a ${resultado.enviados} ${resultado.enviados === 1 ? "inscripta" : "inscriptas"}.`
                : "Guardado. No hubo cambios que avisar."}
          </p>
        )}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Pie enviando={enviando} error={error} guardado={guardado && resultado === null} texto={clase ? "Guardar cambios" : "Crear clase"} />
          {clase && (
            <button
              type="button"
              disabled={enviando}
              onClick={() => suspender(!clase.cancelada)}
              className={`px-4 min-h-[40px] rounded-lg border border-arena-linea ${clase.cancelada ? "" : "text-red-700"}`}
            >
              {clase.cancelada ? "Volver a programarla" : "Suspender clase"}
            </button>
          )}
        </div>
      </form>
    </Modal>
  );
}
