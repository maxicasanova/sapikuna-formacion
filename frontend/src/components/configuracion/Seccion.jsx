import { useEffect, useId, useState } from "react";

/** Recuadro del panel. Con `plegable`, en el celular arranca cerrado y se abre
 * al tocar el título: en los formularios largos la lista de secciones hace de
 * índice. En pantallas grandes siempre está abierto. */
export default function Seccion({ titulo, descripcion, children, acciones, plegable = false, conError = false }) {
  const [abierta, setAbierta] = useState(false);
  const idContenido = useId();

  // El servidor rechazó un campo de esta sección: que se vea cuál.
  useEffect(() => {
    if (conError) setAbierta(true);
  }, [conError]);

  return (
    <section
      // Si al guardar hay un campo mal cargado adentro, se abre para mostrarlo
      // (el navegador no puede señalar un campo oculto).
      onInvalidCapture={plegable ? () => setAbierta(true) : undefined}
      className="rounded-xl border border-arena-borde bg-white p-4 sm:p-6 flex flex-col gap-4"
    >
      <div className={`relative flex items-start justify-between gap-3 ${plegable ? "" : "flex-wrap"}`}>
        <div>
          <h2 className="font-display font-semibold text-xl m-0">{titulo}</h2>
          {descripcion && <p className="m-0 mt-1 text-sm text-tinta-suave">{descripcion}</p>}
        </div>
        {acciones}
        {plegable && (
          <button
            type="button"
            aria-expanded={abierta}
            aria-controls={idContenido}
            aria-label={`${abierta ? "Cerrar" : "Abrir"} ${titulo}`}
            onClick={() => setAbierta((v) => !v)}
            // El ::after hace que se pueda tocar todo el encabezado, no solo "Abrir".
            className="shrink-0 text-sm font-medium text-cochinilla sm:hidden after:absolute after:-inset-4"
          >
            {abierta ? "Cerrar" : "Abrir"} <span aria-hidden="true">{abierta ? "▴" : "▾"}</span>
          </button>
        )}
      </div>
      {plegable ? (
        <div id={idContenido} className={`${abierta ? "flex" : "hidden"} flex-col gap-4 sm:flex`}>{children}</div>
      ) : (
        children
      )}
    </section>
  );
}
