import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// En dev, la API y el admin de Django se sirven por el mismo origen que el
// frontend (proxy de Vite): así la cookie de sesión y la de CSRF funcionan sin
// CORS. En producción, nginx hace lo mismo.
const BACKEND = process.env.VITE_PROXY_TARGET || "http://backend:8000";

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    watch: { usePolling: true, interval: 500 },
    proxy: {
      "/api": { target: BACKEND, changeOrigin: true },
      "/admin": { target: BACKEND, changeOrigin: true },
      "/static": { target: BACKEND, changeOrigin: true },
    },
  },
  build: {
    // Nunca sourcemaps en el bundle de producción.
    sourcemap: mode !== "production",
  },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./src/test/setup.js",
  },
}));
