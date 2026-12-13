import { useEffect, useState } from "react";
import { talleresEscuelaApi } from "../../../api/talleres";
import { useGuardar } from "../../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../../Campo";

const VACIO = { nombre: "", slug: "", bajada: "", descripcion: "", nivel: 1, requisitos: "", video_presentacion: "", precio: "", publicado: false, orden: 0 };

function aSlug(texto) {
  return texto
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 200);
}

/** Datos de un taller (nuevo o existente). El precio vacío muestra "Consultá el precio". */
export default function FormTaller({ taller, onGuardado }) {
  const [datos, setDatos] = useState(VACIO);
  // En un taller nuevo, la dirección sale del nombre hasta que se la edita a mano.
  const [slugTocado, setSlugTocado] = useState(false);
  const { enviando, errores, error, guardado, guardar } = useGuardar();

  useEffect(() => {
    setDatos(taller ? { ...VACIO, ...taller, precio: taller.precio ?? "" } : VACIO);
    setSlugTocado(false);
  }, [taller]);

  const cambiar = (campo) => (e) => {
    const valor = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    if (campo === "slug") setSlugTocado(true);
    const autoSlug = campo === "nombre" && !taller && !slugTocado;
    setDatos((d) => ({ ...d, [campo]: valor, ...(autoSlug ? { slug: aSlug(valor) } : {}) }));
  };

  async function enviar(e) {
    e.preventDefault();
    const cuerpo = {
      nombre: datos.nombre, slug: datos.slug, bajada: datos.bajada, descripcion: datos.descripcion,
      nivel: Number(datos.nivel), requisitos: datos.requisitos, video_presentacion: datos.video_presentacion,
      precio: datos.precio === "" ? null : datos.precio, publicado: datos.publicado, orden: Number(datos.orden) || 0,
    };
    const respuesta = await guardar(() => (taller ? talleresEscuelaApi.actualizar(taller.id, cuerpo) : talleresEscuelaApi.crear(cuerpo)));
    if (respuesta) onGuardado(respuesta.data);
  }

  return (
    <form onSubmit={enviar} className="flex flex-col gap-4" aria-label={taller ? `Datos de ${taller.nombre}` : "Nuevo taller"}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Campo etiqueta="Nombre" error={errores.nombre}>
          <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} required />
        </Campo>
        <Campo etiqueta="Dirección (talleres/…)" error={errores.slug}>
          <input className={CLASES_INPUT} value={datos.slug} onChange={cambiar("slug")} pattern="[a-z0-9-]+" required />
        </Campo>
        <Campo etiqueta="Bajada (una línea)" error={errores.bajada}>
          <input className={CLASES_INPUT} value={datos.bajada} maxLength={300} onChange={cambiar("bajada")} />
        </Campo>
        <Campo etiqueta="Dificultad (ovillos)" error={errores.nivel}>
          <select className={CLASES_INPUT} value={datos.nivel} onChange={cambiar("nivel")}>
            {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{"🧶".repeat(n)} ({n})</option>)}
          </select>
        </Campo>
        <Campo etiqueta="Precio en pesos (vacío: “Consultá el precio”)" error={errores.precio}>
          <input type="number" min="0" step="0.01" className={CLASES_INPUT} value={datos.precio} onChange={cambiar("precio")} />
        </Campo>
        <Campo etiqueta="Video de presentación (link de YouTube, público)" error={errores.video_presentacion}>
          <input className={CLASES_INPUT} value={datos.video_presentacion} onChange={cambiar("video_presentacion")} placeholder="https://youtu.be/…" />
        </Campo>
      </div>
      <Campo etiqueta="Requisitos (se muestran como aviso; no bloquean)" error={errores.requisitos}>
        <input className={CLASES_INPUT} value={datos.requisitos} maxLength={300} onChange={cambiar("requisitos")} placeholder="Ej.: necesitás conocimientos básicos de telar" />
      </Campo>
      <Campo etiqueta="Descripción" error={errores.descripcion}>
        <textarea className={CLASES_INPUT} rows={5} value={datos.descripcion} onChange={cambiar("descripcion")} />
      </Campo>
      <div className="flex flex-wrap items-center gap-4">
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={datos.publicado} onChange={cambiar("publicado")} /> Publicado (se ve en el catálogo)
        </label>
        <label className="flex items-center gap-2 text-sm">
          Orden
          <input type="number" min="0" className="w-20 min-h-[36px] px-2 border border-arena-linea rounded-lg" value={datos.orden} onChange={cambiar("orden")} />
        </label>
        <button type="submit" disabled={enviando} className="ml-auto px-4 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold">
          {enviando ? "Guardando…" : taller ? "Guardar cambios" : "Crear taller"}
        </button>
      </div>
      {guardado && <p className="m-0 text-sm text-green-700" role="status">Guardado.</p>}
      {error && !Object.keys(errores).length && <p className="m-0 text-sm text-cochinilla" role="alert">{error}</p>}
    </form>
  );
}
