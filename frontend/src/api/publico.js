import { client } from "./client";

export const publicoApi = {
  edicion: (slug) => client.get(`/publico/ediciones/${slug}/`),
  portada: (escuela) => client.get(`/publico/escuelas/${escuela}/portada/`),
  institucional: (escuela) => client.get(`/publico/escuelas/${escuela}/institucional/`),
  residencias: (escuela) => client.get(`/publico/escuelas/${escuela}/residencias/`),
  anotarse: (escuela, datos) => client.post(`/publico/escuelas/${escuela}/interesadas/`, datos),
};

export const arrepentimientoApi = {
  enviar: (datos) => client.post("/publico/arrepentimiento/", datos),
};
