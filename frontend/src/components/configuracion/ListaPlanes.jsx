import { useState } from "react";
import { describirPlan } from "../../utils/planes";
import Badge from "../Badge";
import FormPlan, { copiaDePlan } from "./FormPlan";
import Seccion from "./Seccion";

export default function ListaPlanes({ planes, edicionId, onCambio }) {
  const [editando, setEditando] = useState(null); // {plan} | {nuevo: datos?}

  return (
    <Seccion
      titulo="Planes de pago"
      descripcion="Cambiar un precio nunca afecta a quien ya se inscribió."
      acciones={
        <button type="button" onClick={() => setEditando({ nuevo: null })} className="px-4 min-h-[40px] rounded-lg border border-arena-linea font-medium">
          + Nuevo plan
        </button>
      }
    >
      <ul className="m-0 p-0 list-none divide-y divide-arena-borde">
        {planes.map((plan) => {
          const texto = describirPlan(plan);
          return (
            <li key={plan.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-col">
                <strong>{plan.nombre}</strong>
                <span className="text-sm text-tinta-suave">{texto.precio} · {texto.detalle}</span>
              </div>
              <div className="flex items-center gap-3">
                {!plan.activo && <Badge color="gray">Inactivo</Badge>}
                {plan.tiene_inscripciones && <Badge color="blue">Con inscriptas</Badge>}
                <button type="button" onClick={() => setEditando({ plan })} className="text-cochinilla underline">Editar</button>
              </div>
            </li>
          );
        })}
      </ul>
      {planes.length === 0 && <p className="m-0 text-sm text-tinta-suave">Todavía no hay planes para esta cohorte.</p>}
      {editando && (
        <FormPlan
          // key: al pasar de "editar" a "nuevo a partir de este" se arma el formulario de cero.
          key={editando.plan ? `editar-${editando.plan.id}` : `nuevo-${editando.nuevo?.nombre ?? ""}`}
          plan={editando.plan ?? null}
          base={editando.nuevo}
          reemplazaA={editando.reemplazaA}
          edicionId={edicionId}
          onCerrar={() => setEditando(null)}
          onGuardado={() => {
            setEditando(null);
            onCambio();
          }}
          onDuplicar={(plan) => setEditando({ nuevo: copiaDePlan(plan), reemplazaA: plan })}
        />
      )}
    </Seccion>
  );
}
