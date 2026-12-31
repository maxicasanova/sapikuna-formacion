import { useState } from "react";
import { residenciasApi } from "../../api/residencias";
import { useGuardar } from "../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../Campo";
import { Pie } from "./FormCurso";

/** Alta o edición de una residencia. Sin `residencia`, crea una nueva (oculta). */
export default function FormResidencia({ residencia, onGuardada, onBorrada }) {
  const [datos, setDatos] = useState({
    nombre: residencia?.nombre ?? "",
    fecha: residencia?.fecha ?? "",
    lugar: residencia?.lugar ?? "",
    descripcion: residencia?.descripcion ?? "",
    visible: residencia?.visible ?? false,
  });
  const [confirmando, setConfirmando] = useState(false);
  const { enviando, errores, error, guardado, guardar, setGuardado } = useGuardar();
  const cambiar = (campo) => (e) => {
    setGuardado(false);
    setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  };

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() =>
      residencia ? residenciasApi.actualizar(residencia.id, datos) : residenciasApi.crear(datos)
    );
    if (respuesta) onGuardada(respuesta.data);
  }

  async function borrar() {
    setConfirmando(false);
    const respuesta = await guardar(() => residenciasApi.borrar(residencia.id));
    if (respuesta) onBorrada(residencia.id);
  }

  return (
    <form onSubmit={enviar} aria-label={residencia ? residencia.nombre : "Nueva residencia"} className="flex flex-col gap-4">
      <Campo etiqueta="Nombre" error={errores.nombre}>
        <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} maxLength={150} placeholder="Residencia en Tafí del Valle" required />
      </Campo>
      <div className="grid gap-4 sm:grid-cols-2">
        <Campo etiqueta="Fecha (como quieras escribirla)" error={errores.fecha}>
          <input className={CLASES_INPUT} value={datos.fecha} onChange={cambiar("fecha")} maxLength={150} placeholder="Septiembre 2027, a confirmar" />
        </Campo>
        <Campo etiqueta="Lugar" error={errores.lugar}>
          <input className={CLASES_INPUT} value={datos.lugar} onChange={cambiar("lugar")} maxLength={150} placeholder="Tafí del Valle, Tucumán" />
        </Campo>
      </div>
      <Campo etiqueta="Descripción" error={errores.descripcion}>
        <textarea className={`${CLASES_INPUT} min-h-[120px]`} value={datos.descripcion} onChange={cambiar("descripcion")} maxLength={3000} />
      </Campo>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={datos.visible} onChange={cambiar("visible")} />
        Visible en la página
      </label>
      <Pie enviando={enviando} error={error} guardado={guardado} texto={residencia ? "Guardar cambios" : "Crear residencia"} />
      {residencia && (
        <div className="flex flex-wrap items-center gap-3 text-sm">
          {confirmando ? (
            <>
              <span>¿Borrar esta residencia? No se puede deshacer.</span>
              <button type="button" onClick={borrar} disabled={enviando} className="min-h-[44px] text-red-700 font-semibold underline">Sí, borrar</button>
              <button type="button" onClick={() => setConfirmando(false)} className="min-h-[44px] underline">Cancelar</button>
            </>
          ) : (
            <button type="button" onClick={() => setConfirmando(true)} className="min-h-[44px] text-red-700 underline">Borrar</button>
          )}
        </div>
      )}
    </form>
  );
}
