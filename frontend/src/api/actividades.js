import { client } from "./client";

// Espejo de archivos/services.py y actividades/services.py (el backend es el que valida de verdad).
export const LIMITE_ENTREGA = 15 * 1024 * 1024;
export const MAXIMO_ARCHIVOS = 10;

/** Alumna (inscripta confirmada). */
export const actividadesApi = {
  deCohorte: (edicionId) => client.get(`/actividades/ediciones/${edicionId}/`),
  subirArchivo: (archivo) => {
    const datos = new FormData();
    datos.append("archivo", archivo);
    return client.post("/actividades/archivos/", datos);
  },
  entregar: (id, datos) => client.post(`/actividades/${id}/entregar/`, datos),
};

/** Panel (puede_gestionar_campus). */
export const actividadesEscuelaApi = {
  listar: (edicion) => client.get("/escuela/actividades/", { params: { edicion } }),
  crear: (datos) => client.post("/escuela/actividades/", datos),
  actualizar: (id, datos) => client.patch(`/escuela/actividades/${id}/`, datos),
  borrar: (id) => client.delete(`/escuela/actividades/${id}/`),
  entregas: (id) => client.get(`/escuela/actividades/${id}/entregas/`),
  corregir: (entregaId, datos) => client.post(`/escuela/entregas/${entregaId}/corregir/`, datos),
};
