import { client } from "./client";

export const panelApi = {
  ediciones: () => client.get("/escuela/inscripciones/ediciones/"),
  listar: (params) => client.get("/escuela/inscripciones/", { params }),
  detalle: (id) => client.get(`/escuela/inscripciones/${id}/`),
  resumen: (edicion) => client.get("/escuela/inscripciones/resumen/", { params: { edicion } }),
  exportar: (edicion) =>
    client.get("/escuela/inscripciones/exportar/", { params: { edicion }, responseType: "blob" }),
  ofrecerLugar: (id) => client.post(`/escuela/inscripciones/${id}/ofrecer_lugar/`),
  cancelar: (id) => client.post(`/escuela/inscripciones/${id}/cancelar/`),
};
