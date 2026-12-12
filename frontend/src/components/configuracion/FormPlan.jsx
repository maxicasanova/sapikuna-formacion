import { useState } from "react";
import { ofertaApi } from "../../api/oferta";
import { useGuardar } from "../../hooks/useGuardar";
import Campo, { CLASES_INPUT } from "../Campo";
import Modal, { ModalHeader } from "../Modal";
import { Pie } from "./FormCurso";

const TIPOS = [
  ["unico", "Pago único"],
  ["matricula_cuotas", "Matrícula + cuotas"],
  ["cuotas", "Cuotas (la primera confirma la inscripción)"],
];

function inicial(plan, edicionId) {
  return {
    nombre: plan?.nombre ?? "",
    descripcion: plan?.descripcion ?? "",
    moneda: plan?.moneda ?? "ARS",
    tipo: plan?.tipo ?? "unico",
    monto_matricula: plan?.monto_matricula ?? "",
    monto_cuota: plan?.monto_cuota ?? "",
    cantidad_cuotas: plan?.cantidad_cuotas ?? 1,
    fecha_primera_cuota: plan?.fecha_primera_cuota ?? "",
    dia_vencimiento: plan?.dia_vencimiento ?? 10,
    activo: plan?.activo ?? true,
    orden: plan?.orden ?? 0,
    edicion: edicionId,
  };
}

/**
 * Alta o edición de un plan. Si el plan ya tiene inscripciones, el precio y las
 * cuotas no se editan (la API lo rechaza igual): se ofrece crear uno nuevo con
 * esos valores como punto de partida.
 */
export default function FormPlan({ plan, base, reemplazaA, edicionId, onCerrar, onGuardado, onDuplicar }) {
  // plan: el que se edita; base: valores de partida para uno nuevo;
  // reemplazaA: el plan con inscriptas del que sale esta copia.
  const [datos, setDatos] = useState(inicial(plan ?? base, edicionId));
  const [desactivarAnterior, setDesactivarAnterior] = useState(true);
  const { enviando, errores, error, guardado, guardar } = useGuardar();
  const bloqueado = !!plan?.tiene_inscripciones;
  const cambiar = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function enviar(e) {
    e.preventDefault();
    const cuerpo = { ...datos };
    if (cuerpo.tipo === "unico") {
      cuerpo.cantidad_cuotas = 1;
      cuerpo.monto_matricula = null;
      cuerpo.fecha_primera_cuota = null;
    } else if (cuerpo.tipo === "cuotas") {
      cuerpo.monto_matricula = null;
    }
    if (cuerpo.fecha_primera_cuota === "") cuerpo.fecha_primera_cuota = null;
    if (cuerpo.monto_matricula === "") cuerpo.monto_matricula = null;
    if (bloqueado) {
      for (const campo of ["tipo", "moneda", "monto_matricula", "monto_cuota", "cantidad_cuotas", "fecha_primera_cuota", "dia_vencimiento"]) {
        delete cuerpo[campo];
      }
    }
    const respuesta = await guardar(async () => {
      if (plan) return ofertaApi.actualizarPlan(plan.id, cuerpo);
      const creado = await ofertaApi.crearPlan(cuerpo);
      // Así no quedan dos planes parecidos ofrecidos a la vez.
      if (reemplazaA && desactivarAnterior) await ofertaApi.actualizarPlan(reemplazaA.id, { activo: false });
      return creado;
    });
    if (respuesta) onGuardado(respuesta.data);
  }

  const economico = (
    <fieldset disabled={bloqueado} className="grid gap-4 sm:grid-cols-2 border-0 p-0 m-0 min-w-0">
      <Campo etiqueta="Tipo" error={errores.tipo}>
        <select className={CLASES_INPUT} value={datos.tipo} onChange={cambiar("tipo")}>
          {TIPOS.map(([valor, texto]) => <option key={valor} value={valor}>{texto}</option>)}
        </select>
      </Campo>
      <Campo etiqueta="Moneda" error={errores.moneda}>
        <select className={CLASES_INPUT} value={datos.moneda} onChange={cambiar("moneda")}>
          <option value="ARS">Pesos (ARS)</option>
          <option value="USD">Dólares (USD)</option>
        </select>
      </Campo>
      {datos.tipo === "matricula_cuotas" && (
        <Campo etiqueta="Matrícula" error={errores.monto_matricula}>
          <input type="number" min="1" step="0.01" className={CLASES_INPUT} value={datos.monto_matricula} onChange={cambiar("monto_matricula")} />
        </Campo>
      )}
      <Campo etiqueta={datos.tipo === "unico" ? "Precio" : "Monto de cada cuota"} error={errores.monto_cuota}>
        <input type="number" min="1" step="0.01" className={CLASES_INPUT} value={datos.monto_cuota} onChange={cambiar("monto_cuota")} required />
      </Campo>
      {datos.tipo !== "unico" && (
        <>
          <Campo etiqueta="Cantidad de cuotas" error={errores.cantidad_cuotas}>
            <input type="number" min="1" className={CLASES_INPUT} value={datos.cantidad_cuotas} onChange={cambiar("cantidad_cuotas")} />
          </Campo>
          <Campo etiqueta="Vencimiento de la primera cuota" error={errores.fecha_primera_cuota}>
            <input type="date" className={CLASES_INPUT} value={datos.fecha_primera_cuota ?? ""} onChange={cambiar("fecha_primera_cuota")} />
          </Campo>
          <Campo etiqueta="Día de vencimiento de las siguientes (1 a 28)" error={errores.dia_vencimiento}>
            <input type="number" min="1" max="28" className={CLASES_INPUT} value={datos.dia_vencimiento} onChange={cambiar("dia_vencimiento")} />
          </Campo>
        </>
      )}
    </fieldset>
  );

  return (
    <Modal onClose={onCerrar} size="lg" dataTestId="form-plan">
      <ModalHeader>
        <strong className="text-lg">{plan ? "Editar plan" : "Nuevo plan"}</strong>
        <button type="button" onClick={onCerrar} aria-label="Cerrar" className="text-2xl leading-none text-tinta-suave">×</button>
      </ModalHeader>
      <form onSubmit={enviar} className="px-5 py-4 overflow-y-auto flex flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <Campo etiqueta="Nombre" error={errores.nombre}>
            <input className={CLASES_INPUT} value={datos.nombre} onChange={cambiar("nombre")} required />
          </Campo>
          <Campo etiqueta="Detalle (opcional)" error={errores.descripcion}>
            <input className={CLASES_INPUT} value={datos.descripcion} onChange={cambiar("descripcion")} />
          </Campo>
        </div>
        {bloqueado && (
          <div className="rounded-lg bg-arena px-4 py-3 text-sm flex flex-wrap items-center justify-between gap-3">
            <span>Este plan ya tiene inscriptas: el precio y las cuotas no se cambian. Desactivalo y creá uno nuevo.</span>
            <button type="button" className="underline text-cochinilla" onClick={() => onDuplicar(plan)}>
              Crear uno nuevo a partir de este
            </button>
          </div>
        )}
        {economico}
        <div className="flex flex-wrap gap-6 items-end">
          <label className="flex items-center gap-2 text-sm min-h-[44px]">
            <input type="checkbox" checked={datos.activo} onChange={cambiar("activo")} />
            Activo (se ofrece al inscribirse)
          </label>
          <Campo etiqueta="Orden en la página" error={errores.orden}>
            <input type="number" min="0" className={`${CLASES_INPUT} w-24`} value={datos.orden} onChange={cambiar("orden")} />
          </Campo>
        </div>
        {reemplazaA && (
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={desactivarAnterior} onChange={(e) => setDesactivarAnterior(e.target.checked)} />
            Desactivar «{reemplazaA.nombre}» (deja de ofrecerse; sus inscriptas no cambian)
          </label>
        )}
        <Pie enviando={enviando} error={error} guardado={guardado} texto={plan ? "Guardar cambios" : "Crear plan"} />
      </form>
    </Modal>
  );
}

export function copiaDePlan(plan) {
  // Punto de partida para un plan nuevo: mismos valores, sin id ni inscripciones.
  const { id, tiene_inscripciones, total, ...resto } = plan;
  return { ...resto, nombre: `${plan.nombre} (nuevo)`, activo: true };
}
