import { client } from "./client";

export const publicoApi = {
  edicion: (slug) => client.get(`/publico/ediciones/${slug}/`),
};
