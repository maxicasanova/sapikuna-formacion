import { client } from "./client";

/** Residencias y especializaciones (permiso puede_gestionar_oferta). */
export const residenciasApi = {
  listar: () => client.get("/escuela/residencias/"),
  crear: (datos) => client.post("/escuela/residencias/", datos),
  actualizar: (id, datos) => client.patch(`/escuela/residencias/${id}/`, datos),
  borrar: (id) => client.delete(`/escuela/residencias/${id}/`),
};
