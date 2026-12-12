import { formatoMonto } from "./formato";

/** Textos de una opción de pago para la página y el resumen de inscripción. */
export function describirPlan(plan) {
  const m = (valor) => formatoMonto(valor, plan.moneda);
  if (plan.tipo === "unico") {
    return {
      precio: m(plan.monto_cuota),
      detalle: plan.descripcion || "Un solo pago",
      hoy: m(plan.monto_cuota),
      nota: "Un solo pago con tarjeta, débito o dinero en cuenta de Mercado Pago.",
    };
  }
  if (plan.tipo === "matricula_cuotas") {
    return {
      precio: `${plan.cantidad_cuotas} × ${m(plan.monto_cuota)}`,
      detalle: plan.descripcion || `Matrícula ${m(plan.monto_matricula)} y ${plan.cantidad_cuotas} cuotas mensuales`,
      hoy: `${m(plan.monto_matricula)} (matrícula)`,
      nota: "Las cuotas se pagan cada mes. Te avisamos por email antes de cada vencimiento.",
    };
  }
  return {
    precio: `${plan.cantidad_cuotas} × ${m(plan.monto_cuota)}`,
    detalle: plan.descripcion || `${plan.cantidad_cuotas} cuotas mensuales`,
    hoy: `${m(plan.monto_cuota)} (cuota 1)`,
    nota: "Las cuotas siguientes se pagan cada mes. Te avisamos por email antes de cada vencimiento.",
  };
}
