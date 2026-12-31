import { client } from "./client";

/** Talleres asincrónicos (docs/specs/talleres-asincronicos.md). */
export const talleresApi = {
  // Público
  catalogo: () => client.get("/publico/talleres/"),
  taller: (slug) => client.get(`/publico/talleres/${slug}/`),
  pack: (slug) => client.get(`/publico/packs/${slug}/`),
  solicitar: (escuela, datos) => client.post(`/publico/escuelas/${escuela}/solicitudes-talleres/`, datos),
  // Alumna
  mios: () => client.get("/talleres/mios/"),
  miTaller: (slug) => client.get(`/talleres/mios/${slug}/`),
};

/** Panel: contenido (puede_gestionar_talleres). */
export const talleresEscuelaApi = {
  listar: () => client.get("/escuela/talleres/"),
  crear: (datos) => client.post("/escuela/talleres/", datos),
  actualizar: (id, datos) => client.patch(`/escuela/talleres/${id}/`, datos),
  lecciones: (taller) => client.get("/escuela/talleres-lecciones/", { params: { taller } }),
  crearLeccion: (datos) => client.post("/escuela/talleres-lecciones/", datos),
  actualizarLeccion: (id, datos) => client.patch(`/escuela/talleres-lecciones/${id}/`, datos),
  borrarLeccion: (id) => client.delete(`/escuela/talleres-lecciones/${id}/`),
  reordenarLecciones: (taller, ids) => client.post("/escuela/talleres-lecciones/reordenar/", { taller, ids }),
  materiales: (taller) => client.get("/escuela/talleres-materiales/", { params: { taller } }),
  crearMaterial: (datos) => client.post("/escuela/talleres-materiales/", datos),
  borrarMaterial: (id) => client.delete(`/escuela/talleres-materiales/${id}/`),
  subirArchivo: (archivo) => {
    const datos = new FormData();
    datos.append("archivo", archivo);
    return client.post("/escuela/talleres-archivos/", datos);
  },
  packs: () => client.get("/escuela/talleres-packs/"),
  crearPack: (datos) => client.post("/escuela/talleres-packs/", datos),
  actualizarPack: (id, datos) => client.patch(`/escuela/talleres-packs/${id}/`, datos),
  borrarPack: (id) => client.delete(`/escuela/talleres-packs/${id}/`),
};

/** Panel: alumnas (permisos de inscripciones). */
export const accesosApi = {
  listar: (params) => client.get("/escuela/talleres-accesos/", { params }),
  talleres: () => client.get("/escuela/talleres-accesos/talleres/"),
  dar: (datos) => client.post("/escuela/talleres-accesos/", datos),
  quitar: (id) => client.post(`/escuela/talleres-accesos/${id}/quitar/`),
  exportar: (params) => client.get("/escuela/talleres-accesos/exportar/", { params, responseType: "blob" }),
  solicitudes: (params) => client.get("/escuela/talleres-solicitudes/", { params }),
  atender: (id) => client.post(`/escuela/talleres-solicitudes/${id}/atender/`),
};
