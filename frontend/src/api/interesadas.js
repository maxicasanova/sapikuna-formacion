import { client } from "./client";

export const interesadasApi = {
  listar: () => client.get("/escuela/interesadas/"),
  exportar: () => client.get("/escuela/interesadas/exportar/", { responseType: "blob" }),
  // Sin residencia: la lista de la formación.
  estadoAviso: (residencia) => client.get("/escuela/interesadas/estado_aviso/", { params: residencia ? { residencia } : {} }),
  avisar: (residencia) => client.post("/escuela/interesadas/avisar/", residencia ? { residencia } : {}),
  borrar: (id) => client.delete(`/escuela/interesadas/${id}/`),
};

export const escuelaApi = {
  datos: () => client.get("/escuela/datos/"),
  actualizarDatos: (datos) => client.patch("/escuela/datos/", datos),
};
