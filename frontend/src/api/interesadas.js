import { client } from "./client";

export const interesadasApi = {
  listar: () => client.get("/escuela/interesadas/"),
  exportar: () => client.get("/escuela/interesadas/exportar/", { responseType: "blob" }),
  estadoAviso: () => client.get("/escuela/interesadas/estado_aviso/"),
  avisar: () => client.post("/escuela/interesadas/avisar/"),
  borrar: (id) => client.delete(`/escuela/interesadas/${id}/`),
};

export const escuelaApi = {
  datos: () => client.get("/escuela/datos/"),
  actualizarDatos: (datos) => client.patch("/escuela/datos/", datos),
};
