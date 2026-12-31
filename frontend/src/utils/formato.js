const numero = new Intl.NumberFormat("es-AR", { minimumFractionDigits: 0, maximumFractionDigits: 2 });

/** "670000.00" → "ARS 670.000" (los montos llegan como texto exacto). */
export function formatoMonto(monto, moneda = "ARS") {
  if (monto === null || monto === undefined || monto === "") return "";
  return `${moneda} ${numero.format(Number(monto))}`;
}

/** 110 → "1 h 50 min"; 45 → "45 min". */
export function duracionLegible(minutos) {
  if (!minutos) return "";
  const horas = Math.floor(minutos / 60);
  const resto = minutos % 60;
  if (!horas) return `${resto} min`;
  return resto ? `${horas} h ${resto} min` : `${horas} h`;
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

function leerTexto(blob) {
  // FileReader en vez de blob.text(): funciona en todos los navegadores y en jsdom.
  return new Promise((resolve, reject) => {
    const lector = new FileReader();
    lector.onload = () => resolve(lector.result);
    lector.onerror = () => reject(lector.error);
    lector.readAsText(blob);
  });
}

/** Igual que mensajeDeError, para pedidos con responseType "blob" (el error también llega como Blob). */
export async function mensajeDeErrorBlob(error, porDefecto) {
  const datos = error?.response?.data;
  if (datos instanceof Blob) {
    try {
      const json = JSON.parse(await leerTexto(datos));
      return json.detail || porDefecto;
    } catch {
      return porDefecto;
    }
  }
  return mensajeDeError(error, porDefecto);
}

export function erroresPorCampo(error) {
  const errores = { ...(error?.response?.data?.errors || {}) };
  // Las validaciones de contraseña de Django llegan como error general del formulario.
  if (errores.non_field_errors && !errores.password) errores.password = errores.non_field_errors;
  // Todos los motivos juntos: con uno solo por vez, una contraseña rechazada
  // obliga a probar varias veces hasta dar con todas las reglas.
  return Object.fromEntries(
    Object.entries(errores).map(([campo, mensajes]) => [campo, Array.isArray(mensajes) ? mensajes.join(" ") : String(mensajes)])
  );
}

const ZONA = "America/Argentina/Buenos_Aires";

/** Hoy en Argentina como "2027-04-20" (para comparar con fechas sin hora). */
export function hoyEnArgentina(ahora = new Date()) {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: ZONA, year: "numeric", month: "2-digit", day: "2-digit" }).format(ahora);
}

/** Instante ISO → valor para <input type="datetime-local"> en hora de Argentina. */
export function aInputLocal(instanteIso) {
  if (!instanteIso) return "";
  return new Intl.DateTimeFormat("sv-SE", {
    timeZone: ZONA, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
  })
    .format(new Date(instanteIso))
    .replace(" ", "T");
}

/** Valor de <input type="datetime-local"> (hora de Argentina) → ISO con zona. */
export function desdeInputLocal(valor) {
  return valor ? `${valor}:00-03:00` : null;
}

/** "jueves 10/04 · 18:00" en hora de Argentina (armado por partes: el
 * separador de fecha de Intl cambia entre versiones de ICU). */
export function diaYHora(instanteIso) {
  const partes = Object.fromEntries(
    new Intl.DateTimeFormat("es-AR", {
      timeZone: ZONA, weekday: "long", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    })
      .formatToParts(new Date(instanteIso))
      .map((p) => [p.type, p.value])
  );
  return `${partes.weekday} ${partes.day}/${partes.month} · ${partes.hour}:${partes.minute}`;
}

/** 1536000 → "1,5 MB" */
export function tamanioLegible(bytes) {
  if (bytes == null) return "";
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toLocaleString("es-AR", { maximumFractionDigits: 1 })} MB`;
}
