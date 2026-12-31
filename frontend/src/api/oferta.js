import { client } from "./client";

export const ofertaApi = {
  cursos: () => client.get("/escuela/cursos/"),
  crearCurso: (datos) => client.post("/escuela/cursos/", datos),
  actualizarCurso: (id, datos) => client.patch(`/escuela/cursos/${id}/`, datos),
  ediciones: (curso) => client.get("/escuela/ediciones/", { params: { curso } }),
  crearEdicion: (datos) => client.post("/escuela/ediciones/", datos),
  actualizarEdicion: (id, datos) => client.patch(`/escuela/ediciones/${id}/`, datos),
  destacarEdicion: (id) => client.post(`/escuela/ediciones/${id}/destacar/`),
  planes: (edicion) => client.get("/escuela/planes/", { params: { edicion } }),
  crearPlan: (datos) => client.post("/escuela/planes/", datos),
  actualizarPlan: (id, datos) => client.patch(`/escuela/planes/${id}/`, datos),
};

export const paginaApi = {
  cursos: () => client.get("/escuela/paginas/"),
  obtener: (curso) => client.get(`/escuela/cursos/${curso}/pagina/`),
  guardar: (curso, contenido) => client.put(`/escuela/cursos/${curso}/pagina/`, { contenido }),
};

/** Página "La escuela" (permiso puede_editar_pagina). */
export const paginaEscuelaApi = {
  obtener: () => client.get("/escuela/pagina/"),
  guardar: (contenido) => client.put("/escuela/pagina/", { contenido }),
};
