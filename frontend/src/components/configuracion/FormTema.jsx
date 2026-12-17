import { useEffect, useRef, useState } from "react";
import { escuelaApi } from "../../api/interesadas";
import { previsualizarTema, TEMA_POR_DEFECTO, TEMAS, terminarVistaPrevia } from "../../config/temas";
import { mensajeDeError } from "../../utils/formato";
import Seccion from "./Seccion";

/** Selector de paleta y tipografías del sitio. Al elegir, se ve al instante en
 * toda la pantalla; si no se guarda, al salir vuelve el tema guardado. */
export default function FormTema() {
  const [guardado, setGuardado] = useState(null);
  const [elegido, setElegido] = useState(null);
  const [estado, setEstado] = useState({ enviando: false, error: null, listo: false });
  const guardadoRef = useRef(null);

  useEffect(() => {
    escuelaApi
      .datos()
      .then(({ data }) => {
        const tema = data.tema || TEMA_POR_DEFECTO;
        guardadoRef.current = tema;
        setGuardado(tema);
        setElegido(tema);
      })
      .catch((e) => setEstado({ enviando: false, error: mensajeDeError(e), listo: false }));
    // Al salir de Configuración sin guardar, el sitio vuelve al tema guardado.
    return () => {
      terminarVistaPrevia(guardadoRef.current || TEMA_POR_DEFECTO);
    };
  }, []);

  function elegir(id) {
    setElegido(id);
    setEstado({ enviando: false, error: null, listo: false });
    previsualizarTema(id);
  }

  async function guardar() {
    setEstado({ enviando: true, error: null, listo: false });
    try {
      const { data } = await escuelaApi.actualizarDatos({ tema: elegido });
      guardadoRef.current = data.tema;
      setGuardado(data.tema);
      terminarVistaPrevia(data.tema);
      setEstado({ enviando: false, error: null, listo: true });
    } catch (e) {
      setEstado({ enviando: false, error: mensajeDeError(e, "No se pudo guardar el tema."), listo: false });
    }
  }

  return (
    <Seccion titulo="Colores y tipografías" descripcion="Elegí una propuesta: se ve al instante. Cuando te guste, guardala y la ve todo el sitio.">
      {elegido && (
        <>
          <div role="radiogroup" aria-label="Tema del sitio" className="grid gap-4 sm:grid-cols-3">
            {TEMAS.map((t) => {
              const activo = t.id === elegido;
              return (
                <button
                  key={t.id}
                  type="button"
                  role="radio"
                  aria-checked={activo}
                  onClick={() => elegir(t.id)}
                  className={`text-left rounded-xl border-2 p-4 flex flex-col gap-3 bg-white ${activo ? "border-cochinilla" : "border-arena-borde"}`}
                >
                  <div className="flex gap-1.5" aria-hidden="true">
                    {t.colores.map((c) => (
                      <span key={c} className="w-8 h-8 rounded-full border border-black/10" style={{ backgroundColor: c }} />
                    ))}
                  </div>
                  <span style={{ fontFamily: t.titulos }} className="text-2xl font-bold leading-tight">
                    {t.nombre}
                  </span>
                  <span style={{ fontFamily: t.texto }} className="text-sm text-tinta-suave">
                    {t.descripcion}
                  </span>
                  {t.id === guardado && <span className="text-xs font-semibold text-green-800">Es el que se ve hoy en el sitio</span>}
                </button>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={guardar}
              disabled={estado.enviando || elegido === guardado}
              className="px-5 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold disabled:opacity-60"
            >
              {estado.enviando ? "Guardando…" : "Usar este tema en el sitio"}
            </button>
            {elegido !== guardado && <span className="text-sm text-tinta-suave">Es una vista previa: todavía no se guardó.</span>}
            {estado.listo && <span className="text-sm text-green-800" role="status">Listo, el sitio ya usa este tema.</span>}
          </div>
        </>
      )}
      {estado.error && <p className="m-0 text-sm text-cochinilla" role="alert">{estado.error}</p>}
    </Seccion>
  );
}
