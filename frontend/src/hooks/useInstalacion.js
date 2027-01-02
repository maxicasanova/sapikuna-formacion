import { useSyncExternalStore } from "react";
import { instalar, sePuedeInstalar, suscribir } from "../utils/instalacion";

/** Si el navegador permite instalar el sitio como app, y cómo hacerlo. */
export function useInstalacion() {
  return { instalable: useSyncExternalStore(suscribir, sePuedeInstalar), instalar };
}
