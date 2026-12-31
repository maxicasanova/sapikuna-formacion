import { client } from "./client";

// El frontend manda ids (edición y plan), nunca montos: los calcula el backend.
export const inscripcionesApi = {
  crear: (datos) => client.post("/inscripciones/", datos),
  detalle: (id) => client.get(`/inscripciones/${id}/`),
  mias: () => client.get("/inscripciones/mias/"),
  reintentarPago: (id) => client.post(`/inscripciones/${id}/reintentar_pago/`),
};
