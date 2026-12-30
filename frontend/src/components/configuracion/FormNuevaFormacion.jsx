import { useState } from "react";
import { ofertaApi } from "../../api/oferta";
import { useGuardar } from "../../hooks/useGuardar";
import { MODALIDADES } from "../../utils/modalidades";
import Campo, { CLASES_INPUT } from "../Campo";
import Modal, { ModalHeader } from "../Modal";
import { Pie } from "./FormCurso";

/** Alta de una formación. Nace sin publicar: el resto se completa después. */
export default function FormNuevaFormacion({ onCerrar, onCreada }) {
  const [datos, setDatos] = useState({ nombre: "", bajada: "", modalidad: "hibrida" });
  const { enviando, errores, error, guardar } = useGuardar();
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => ofertaApi.crearCurso(datos));
    if (respuesta) onCreada(respuesta.data);
  }

  return (
    <Modal onClose={onCerrar} cerrableConBackdrop={false} size="lg" dataTestId="form-nueva-formacion">
      <ModalHeader>
        <strong className="text-lg">Nueva formación</strong>
        <button type="button" onClick={onCerrar} aria-label="Cerrar" className="text-2xl leading-none text-tinta-suave">×</button>
      </ModalHeader>
      <form onSubmit={enviar} className="px-5 py-4 overflow-y-auto flex flex-col gap-4">
        <p className="m-0 text-sm text-tinta-suave">
          Queda sin publicar hasta que vos la publiques. Después le agregás la cohorte y los planes de pago.
        </p>
        <Campo etiqueta="Nombre" error={errores.nombre}>
          <input className={CLASES_INPUT} autoFocus value={datos.nombre} onChange={cambiar("nombre")} maxLength={200} required />
        </Campo>
        <Campo etiqueta="Bajada (opcional, una frase debajo del título)" error={errores.bajada}>
          <input className={CLASES_INPUT} value={datos.bajada} onChange={cambiar("bajada")} maxLength={300} />
        </Campo>
        <Campo etiqueta="Modalidad" error={errores.modalidad}>
          <select className={CLASES_INPUT} value={datos.modalidad} onChange={cambiar("modalidad")}>
            {MODALIDADES.map(([valor, texto]) => <option key={valor} value={valor}>{texto}</option>)}
          </select>
        </Campo>
        <Pie enviando={enviando} error={error} texto="Crear formación" />
      </form>
    </Modal>
  );
}
