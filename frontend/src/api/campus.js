import { client } from "./client";

export const campusApi = {
  miFormacion: (edicionId) => client.get(`/campus/ediciones/${edicionId}/`),
};

export const campusEscuelaApi = {
  ediciones: () => client.get("/escuela/campus/ediciones/"),
  modulos: (edicion) => client.get("/escuela/campus/modulos/", { params: { edicion } }),
  crearModulo: (datos) => client.post("/escuela/campus/modulos/", datos),
  actualizarModulo: (id, datos) => client.patch(`/escuela/campus/modulos/${id}/`, datos),
  borrarModulo: (id) => client.delete(`/escuela/campus/modulos/${id}/`),
  materiales: (edicion) => client.get("/escuela/campus/materiales/", { params: { edicion } }),
  crearMaterial: (datos) => client.post("/escuela/campus/materiales/", datos),
  actualizarMaterial: (id, datos) => client.patch(`/escuela/campus/materiales/${id}/`, datos),
  borrarMaterial: (id) => client.delete(`/escuela/campus/materiales/${id}/`),
  clases: (edicion) => client.get("/escuela/campus/clases/", { params: { edicion } }),
  crearClase: (datos) => client.post("/escuela/campus/clases/", datos),
  actualizarClase: (id, datos, avisar) =>
    client.patch(`/escuela/campus/clases/${id}/`, datos, { params: { avisar: avisar ? "true" : "false" } }),
};
