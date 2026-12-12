const numero = new Intl.NumberFormat("es-AR", { minimumFractionDigits: 0, maximumFractionDigits: 2 });

/** "670000.00" → "ARS 670.000" (los montos llegan como texto exacto). */
export function formatoMonto(monto, moneda = "ARS") {
  if (monto === null || monto === undefined || monto === "") return "";
  return `${moneda} ${numero.format(Number(monto))}`;
}

/** "2027-04-05" → "05/04/2027" sin correrse de día por la zona horaria. */
export function formatoFecha(fechaIso) {
  if (!fechaIso) return "";
  const [anio, mes, dia] = fechaIso.slice(0, 10).split("-");
  return `${dia}/${mes}/${anio}`;
}

/** Instante ISO → "05/04/2027 14:30" en hora de Argentina. */
export function formatoFechaHora(instanteIso) {
  if (!instanteIso) return "";
  return new Intl.DateTimeFormat("es-AR", {
    timeZone: "America/Argentina/Buenos_Aires",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(instanteIso));
}

const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

/** ("2027-04-05", "2027-09-17") → "abril a septiembre de 2027". */
export function rangoMeses(inicioIso, finIso) {
  if (!inicioIso || !finIso) return "";
  const [ai, mi] = inicioIso.split("-").map(Number);
  const [af, mf] = finIso.split("-").map(Number);
  if (ai === af) return `${MESES[mi - 1]} a ${MESES[mf - 1]} de ${af}`;
  return `${MESES[mi - 1]} de ${ai} a ${MESES[mf - 1]} de ${af}`;
}

/** Mensaje legible de un error de la API ({code, detail, errors}). */
export function mensajeDeError(error, porDefecto = "Algo salió mal. Probá de nuevo en un rato.") {
  const datos = error?.response?.data;
  if (datos?.errors) {
    const primero = Object.values(datos.errors)[0];
    if (Array.isArray(primero) && primero.length) return String(primero[0]);
  }
  return datos?.detail || porDefecto;
}

export function erroresPorCampo(error) {
  const errores = error?.response?.data?.errors || {};
  return Object.fromEntries(
    Object.entries(errores).map(([campo, mensajes]) => [campo, Array.isArray(mensajes) ? mensajes[0] : String(mensajes)])
  );
}
