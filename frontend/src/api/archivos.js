import { client } from "./client";

const MB = 1024 * 1024;
// Espejo de archivos/services.py (el backend es el que valida de verdad).
export const LIMITE_FOTO = 15 * MB;
export const LIMITE_MATERIAL = 30 * MB;

function subir(ruta, archivo) {
  const datos = new FormData();
  datos.append("archivo", archivo);
  return client.post(ruta, datos);
}

export const archivosApi = {
  subirFoto: (archivo) => subir("/escuela/archivos/fotos/", archivo),
  subirMaterial: (archivo) => subir("/escuela/archivos/material/", archivo),
};
