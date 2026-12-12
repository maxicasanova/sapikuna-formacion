import { client } from "./client";

export const ofertaApi = {
  cursos: () => client.get("/escuela/cursos/"),
  actualizarCurso: (id, datos) => client.patch(`/escuela/cursos/${id}/`, datos),
  ediciones: (curso) => client.get("/escuela/ediciones/", { params: { curso } }),
  crearEdicion: (datos) => client.post("/escuela/ediciones/", datos),
  actualizarEdicion: (id, datos) => client.patch(`/escuela/ediciones/${id}/`, datos),
  planes: (edicion) => client.get("/escuela/planes/", { params: { edicion } }),
  crearPlan: (datos) => client.post("/escuela/planes/", datos),
  actualizarPlan: (id, datos) => client.patch(`/escuela/planes/${id}/`, datos),
};
