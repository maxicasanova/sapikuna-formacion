import { useState } from "react";
import { actividadesEscuelaApi } from "../../api/actividades";
import { useGuardar } from "../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../Campo";
import { Pie } from "../configuracion/FormCurso";
import Modal, { ModalHeader } from "../Modal";

/** Alta o edición de una actividad. Al publicarla, las alumnas reciben un aviso en la campanita. */
export default function FormActividad({ actividad, modulos, onCerrar, onGuardado }) {
  const [datos, setDatos] = useState({
    modulo: actividad?.modulo ?? modulos[0]?.id ?? "",
    titulo: actividad?.titulo ?? "",
    consigna: actividad?.consigna ?? "",
    fecha_limite: actividad?.fecha_limite ?? "",
    publicada: actividad?.publicada ?? true,
  });
  const [confirmando, setConfirmando] = useState(false);
  const { enviando, errores, error, guardar } = useGuardar();
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const cuerpo = { ...datos, fecha_limite: datos.fecha_limite || null };
    const respuesta = await guardar(() =>
      actividad ? actividadesEscuelaApi.actualizar(actividad.id, cuerpo) : actividadesEscuelaApi.crear(cuerpo)
    );
    if (respuesta) onGuardado();
  }

  async function borrar() {
    const respuesta = await guardar(() => actividadesEscuelaApi.borrar(actividad.id));
    if (respuesta) onGuardado();
    else setConfirmando(false);
  }

  return (
    <Modal onClose={onCerrar} size="lg" cerrableConBackdrop={false} dataTestId="form-actividad">
      <ModalHeader>
        <strong className="text-lg">{actividad ? "Editar actividad" : "Nueva actividad"}</strong>
        <button type="button" onClick={onCerrar} aria-label="Cerrar" className="min-h-11 min-w-11 text-2xl leading-none text-tinta-suave">×</button>
      </ModalHeader>
      <form onSubmit={enviar} className="flex flex-col gap-4 overflow-y-auto px-5 py-4">
        <Campo etiqueta="Título" error={errores.titulo}>
          <input className={CLASES_INPUT} value={datos.titulo} onChange={cambiar("titulo")} maxLength={200} required />
        </Campo>
        <Campo etiqueta="Consigna" error={errores.consigna} ayuda="Qué tienen que hacer y qué fotos necesitás ver.">
          <textarea className={`${CLASES_INPUT} min-h-[140px]`} value={datos.consigna} onChange={cambiar("consigna")} maxLength={5000} required />
        </Campo>
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Módulo" error={errores.modulo}>
            <select className={CLASES_INPUT} value={datos.modulo} onChange={cambiar("modulo")} required>
              {modulos.map((m) => <option key={m.id} value={m.id}>{m.titulo}</option>)}
            </select>
          </Campo>
          <Campo etiqueta="Entregar hasta (opcional)" error={errores.fecha_limite} ayuda="Después de esa fecha también pueden entregar: queda como fuera de término.">
            <input type="date" className={CLASES_INPUT} value={datos.fecha_limite} onChange={cambiar("fecha_limite")} />
          </Campo>
        </div>
        <label className="flex min-h-11 items-center gap-2 text-sm">
          <input type="checkbox" className="h-5 w-5 accent-cochinilla" checked={datos.publicada} onChange={cambiar("publicada")} />
          Publicada: las alumnas la ven y reciben un aviso
        </label>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Pie enviando={enviando} error={error} texto={actividad ? "Guardar cambios" : "Crear actividad"} />
          {actividad && actividad.total_entregas === 0 && (
            confirmando ? (
              <span className="flex flex-wrap items-center gap-3 text-sm">
                ¿Borrarla?
                <button type="button" onClick={borrar} disabled={enviando} className="min-h-11 text-red-700 underline">Sí, borrar</button>
                <button type="button" onClick={() => setConfirmando(false)} className="min-h-11 px-2 underline">No</button>
              </span>
            ) : (
              <button type="button" onClick={() => setConfirmando(true)} className="min-h-11 text-sm text-red-700 underline">Borrar actividad</button>
            )
          )}
        </div>
      </form>
    </Modal>
  );
}
