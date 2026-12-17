// Temas del sitio. Los colores reales están en src/index.css (variables CSS);
// acá van los datos para mostrar el selector en Configuración.
export const TEMAS = [
  {
    id: "original",
    nombre: "Original",
    descripcion: "Cochinilla y arena, la que tiene el sitio desde el principio.",
    colores: ["#FAF8F5", "#9E2A3A", "#F6F1EA", "#1C1A17"],
    titulos: '"Bricolage Grotesque", system-ui, sans-serif',
    texto: "Inter, system-ui, sans-serif",
  },
  {
    id: "poncho",
    nombre: "Poncho tucumano",
    descripcion: "Lana natural, bordó poncho, vicuña y azul colonial. Inspirada en el poncho tucumano y la Casa Histórica.",
    colores: ["#F3EEE4", "#8A3F4D", "#9A7A4E", "#5D7290"],
    titulos: '"Cormorant Garamond", Georgia, serif',
    texto: "Lato, system-ui, sans-serif",
  },
  {
    id: "tierra",
    nombre: "Tierra y patrimonio",
    descripcion: "Lino natural, nogal, terracota, azul Casa Histórica y carbón.",
    colores: ["#E8DFD0", "#7A5A3A", "#B96A43", "#27384A", "#2E2B29"],
    titulos: '"Cormorant Garamond", Georgia, serif',
    texto: "Lato, system-ui, sans-serif",
  },
];

export const TEMA_POR_DEFECTO = "original";

const CLAVE = "sapikuna-tema";

/** Aplica el tema a todo el sitio y lo recuerda para la próxima carga (index.html lo lee antes de pintar). */
export function aplicarTema(id) {
  const tema = TEMAS.some((t) => t.id === id) ? id : TEMA_POR_DEFECTO;
  document.documentElement.dataset.tema = tema;
  try {
    localStorage.setItem(CLAVE, tema);
  } catch {
    // Sin almacenamiento (modo privado estricto): igual queda aplicado en esta visita.
  }
  return tema;
}
