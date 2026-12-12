import { client } from "./client";

export const publicoApi = {
  edicion: (slug) => client.get(`/publico/ediciones/${slug}/`),
};

export const arrepentimientoApi = {
  enviar: (datos) => client.post("/publico/arrepentimiento/", datos),
};
