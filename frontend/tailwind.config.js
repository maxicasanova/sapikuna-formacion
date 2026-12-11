/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        cochinilla: { DEFAULT: "#9E2A3A", oscuro: "#7A1F2D", suave: "#FBF4F3" },
        arena: { DEFAULT: "#F6F1EA", borde: "#E7E0D6", linea: "#CFC6B8" },
        tinta: { DEFAULT: "#1C1A17", media: "#3D3832", suave: "#5E5850" },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
