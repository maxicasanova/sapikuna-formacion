import "@testing-library/jest-dom";
import { vi } from "vitest";

// La campanita está en el encabezado de todas las páginas: en las pruebas no consulta la API.
vi.mock("../api/notificaciones", () => ({
  notificacionesApi: { ultimas: vi.fn(() => Promise.resolve({ data: { sin_leer: 0, resultados: [] } })), leer: vi.fn(() => Promise.resolve({ data: {} })) },
}));
