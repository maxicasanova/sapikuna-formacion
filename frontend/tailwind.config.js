/** Color de un tema como variable CSS, con soporte para opacidad (`bg-arena/50`). */
const v = (nombre) => `rgb(var(--color-${nombre}) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      // Los colores y las tipografías salen de variables CSS (src/index.css):
      // cada tema de src/config/temas.js define las suyas. "cochinilla" es el
      // color principal (botones, acentos), "arena" las superficies y "tinta" el texto.
      colors: {
        cochinilla: { DEFAULT: v("primario"), oscuro: v("primario-oscuro"), suave: v("primario-suave") },
        arena: { DEFAULT: v("arena"), borde: v("arena-borde"), linea: v("arena-linea") },
        tinta: { DEFAULT: v("tinta"), media: v("tinta-media"), suave: v("tinta-suave") },
        fondo: v("fondo"),
      },
      fontFamily: {
        // Cada tema define la lista completa (con su respaldo serif o sans).
        display: ["var(--fuente-titulos)"],
        sans: ["var(--fuente-texto)"],
      },
    },
  },
  plugins: [],
};
