import { client } from "./client";

/** La campanita: avisos de quien está logueado. */
export const notificacionesApi = {
  ultimas: () => client.get("/notificaciones/"),
  leer: (hasta) => client.post("/notificaciones/leer/", { hasta }),
};
