import { client } from "./client";

// Manda solo el id de la cuota: el monto lo calcula el backend.
export const pagosApi = {
  pagarCuota: (id) => client.post(`/pagos/${id}/pagar/`),
};
