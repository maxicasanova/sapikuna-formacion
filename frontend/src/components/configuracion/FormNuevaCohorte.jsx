import { useState } from "react";
import { ofertaApi } from "../../api/oferta";
import { useGuardar } from "../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../Campo";
import Modal, { ModalHeader } from "../Modal";
import { Pie } from "./FormCurso";

/** Alta de una cohorte con lo mínimo. Nace con la inscripción cerrada. */
export default function FormNuevaCohorte({ curso, onCerrar, onCreada }) {
  const [datos, setDatos] = useState({ nombre: "", fecha_inicio: "", fecha_fin: "", cupo: "" });
  const { enviando, errores, error, guardar } = useGuardar();
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const cuerpo = { ...datos, curso: curso.id, cupo: datos.cupo ? Number(datos.cupo) : null };
    const respuesta = await guardar(() => ofertaApi.crearEdicion(cuerpo));
    if (respuesta) onCreada(respuesta.data);
  }

  return (
    <Modal onClose={onCerrar} cerrableConBackdrop={false} size="lg" dataTestId="form-nueva-cohorte">
      <ModalHeader>
        <strong className="text-lg">Nueva cohorte de {curso.nombre}</strong>
        <button type="button" onClick={onCerrar} aria-label="Cerrar" className="text-2xl leading-none text-tinta-suave">×</button>
      </ModalHeader>
      <form onSubmit={enviar} className="px-5 py-4 overflow-y-auto flex flex-col gap-4">
        <p className="m-0 text-sm text-tinta-suave">
          Se crea con la inscripción cerrada. Cuando tenga sus planes de pago, la abrís vos.
        </p>
        <Campo etiqueta="Nombre de la cohorte" error={errores.nombre}>
          <input className={CLASES_INPUT} autoFocus value={datos.nombre} onChange={cambiar("nombre")} maxLength={150} placeholder="Cohorte abril 2028" required />
        </Campo>
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Empieza" error={errores.fecha_inicio}>
            <input type="date" className={CLASES_INPUT} value={datos.fecha_inicio} onChange={cambiar("fecha_inicio")} required />
          </Campo>
          <Campo etiqueta="Termina" error={errores.fecha_fin}>
            <input type="date" className={CLASES_INPUT} value={datos.fecha_fin} onChange={cambiar("fecha_fin")} required />
          </Campo>
        </div>
        <Campo etiqueta="Cupo (vacío: sin límite de lugares)" error={errores.cupo}>
          <input type="number" min="1" className={CLASES_INPUT} value={datos.cupo} onChange={cambiar("cupo")} />
        </Campo>
        <Pie enviando={enviando} error={error} texto="Crear cohorte" />
      </form>
    </Modal>
  );
}
