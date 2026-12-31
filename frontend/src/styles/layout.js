// Única fuente de verdad del ancho de página (misma convención que TuClub).
// Componer con clases extra vía template string, nunca reescribir el max-w.
export const PAGE_CONTAINER = "max-w-[1160px] mx-auto px-6";

/** Links sueltos (menús, pie, "Ver taller →"): al menos 44 px de alto para tocarlos en el celular. */
export const CLASES_TOCABLE = "inline-flex items-center min-h-11";

/** Acciones de texto del panel (Editar, Quitar…): cómodas de tocar en el celular, sin separar los renglones en pantallas grandes. */
export const CLASES_ACCION = "inline-flex items-center min-h-11 sm:min-h-0";

/** Botón o link dentro de una frase: agranda el área de toque sin mover el texto. */
export const CLASES_TOCABLE_EN_TEXTO = "inline-block py-3 -my-3";

/** Casilla de aceptación en formularios públicos: más grande y con el color de la marca. */
export const CLASES_CASILLA = "mt-0.5 h-5 w-5 shrink-0 accent-cochinilla";
