/** Error de un campo anidado: los errores del backend vienen con la misma forma que el contenido. */
export function errorDe(errores, ...camino) {
  let actual = errores;
  for (const paso of camino) {
    if (actual == null) return null;
    actual = actual[paso];
  }
  if (Array.isArray(actual) && typeof actual[0] === "string") return actual[0];
  return null;
}

/** Si hay algún error en alguna de esas claves del contenido (una sección del formulario). */
export function hayErrorEn(errores, ...claves) {
  return claves.some((clave) => listarErrores(errores?.[clave]).length > 0);
}

/** Todos los errores (anidados) como "Programa › cátedras 2 › título: mensaje", para no perder ninguno.
 * `nombres` traduce las claves del contenido a palabras. */
export function listarErrores(errores, nombres = {}, camino = []) {
  if (Array.isArray(errores) && errores.every((x) => typeof x === "string")) {
    return [`${camino.filter(Boolean).join(" › ")}${camino.some(Boolean) ? ": " : ""}${errores[0]}`];
  }
  if (errores && typeof errores === "object") {
    return Object.entries(errores).flatMap(([clave, valor]) =>
      listarErrores(valor, nombres, [...camino, /^\d+$/.test(clave) ? String(Number(clave) + 1) : nombres[clave] ?? clave])
    );
  }
  return [];
}
