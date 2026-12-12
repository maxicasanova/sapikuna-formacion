import { useCallback, useEffect, useRef, useState } from "react";
import { inscripcionesApi } from "../api/inscripciones";

const INTERVALO_MS = 3000;
const ESPERA_MAXIMA_MS = 60000;

/**
 * Trae una inscripción propia y, mientras el pago siga pendiente, la vuelve a
 * consultar cada 3 s hasta 60 s (la confirmación la manda Mercado Pago por
 * webhook, puede tardar unos segundos después de volver del checkout).
 */
export function useInscripcionConEspera(id) {
  const [inscripcion, setInscripcion] = useState(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);
  const [esperaAgotada, setEsperaAgotada] = useState(false);
  const inicio = useRef(Date.now());

  const consultar = useCallback(async () => {
    try {
      const { data } = await inscripcionesApi.detalle(id);
      setInscripcion(data);
      setError(null);
      return data;
    } catch (e) {
      // Un corte momentáneo no borra lo que ya se mostró: se sigue intentando.
      setError(e);
      return undefined;
    } finally {
      setCargando(false);
    }
  }, [id]);

  useEffect(() => {
    let activo = true;
    let temporizador;
    inicio.current = Date.now();
    setEsperaAgotada(false);

    async function ciclo() {
      const data = await consultar();
      if (!activo) return;
      if (data === undefined) {
        // Error de red: reintentar mientras quede tiempo de espera.
        if (Date.now() - inicio.current < ESPERA_MAXIMA_MS) temporizador = setTimeout(ciclo, INTERVALO_MS);
        else setEsperaAgotada(true);
        return;
      }
      const pagoRechazado = data?.pagos?.some((p) => p.estado === "rechazado");
      const sigueEsperando = data?.estado === "pendiente_pago" && !pagoRechazado;
      if (!sigueEsperando) return;
      if (Date.now() - inicio.current >= ESPERA_MAXIMA_MS) {
        setEsperaAgotada(true);
        return;
      }
      temporizador = setTimeout(ciclo, INTERVALO_MS);
    }
    ciclo();
    return () => {
      activo = false;
      clearTimeout(temporizador);
    };
  }, [consultar]);

  return { inscripcion, setInscripcion, cargando, error, esperaAgotada };
}
