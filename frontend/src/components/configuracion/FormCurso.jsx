import { useState } from "react";
import { ofertaApi } from "../../api/oferta";
import { useGuardar } from "../../hooks/useGuardar";
import { MODALIDADES } from "../../utils/modalidades";
import Campo, { CLASES_INPUT } from "../Campo";
import Seccion from "./Seccion";

export default function FormCurso({ curso, onGuardado }) {
  const [datos, setDatos] = useState({
    nombre: curso.nombre,
    bajada: curso.bajada,
    descripcion: curso.descripcion,
    modalidad: curso.modalidad,
    publicado: curso.publicado,
  });
  const { enviando, errores, error, guardado, guardar } = useGuardar();
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const respuesta = await guardar(() => ofertaApi.actualizarCurso(curso.id, datos));
    if (respuesta) onGuardado(respuesta.data);
  }

  return (
    <Seccion titulo="Formación" descripcion="Nombre y textos principales que se ven en la página.">
      <form onSubmit={enviar} className="flex flex-col gap-4">
        <Campo etiqueta="Nombre" error={errores.nombre}>
          <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} required />
        </Campo>
        <Campo etiqueta="Bajada (una frase debajo del título)" error={errores.bajada}>
          <input className={CLASES_INPUT} value={datos.bajada} onChange={cambiar("bajada")} maxLength={300} />
        </Campo>
        <Campo etiqueta="Modalidad" error={errores.modalidad}>
          <select className={CLASES_INPUT} value={datos.modalidad} onChange={cambiar("modalidad")}>
            {MODALIDADES.map(([valor, texto]) => <option key={valor} value={valor}>{texto}</option>)}
          </select>
        </Campo>
        <Campo etiqueta="Descripción" error={errores.descripcion}>
          <textarea className={`${CLASES_INPUT} min-h-[96px]`} value={datos.descripcion} onChange={cambiar("descripcion")} />
        </Campo>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={datos.publicado} onChange={cambiar("publicado")} />
          Publicada (se ve en el sitio)
        </label>
        <Pie enviando={enviando} error={error} guardado={guardado} />
      </form>
    </Seccion>
  );
}

export function Pie({ enviando, error, guardado, texto = "Guardar cambios" }) {
  return (
    <div className="flex flex-wrap items-center gap-3">
      <button type="submit" disabled={enviando} className="px-5 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold disabled:opacity-60">
        {enviando ? "Guardando…" : texto}
      </button>
      {guardado && <span className="text-sm text-green-800" role="status">Guardado.</span>}
      {error && <span className="text-sm text-cochinilla" role="alert">{error}</span>}
    </div>
  );
}
