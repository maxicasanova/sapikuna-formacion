import { LEGALES_REVISADOS } from "../config/sitio";
import { PAGE_CONTAINER } from "../styles/layout";
import Encabezado from "./Encabezado";
import PiePagina from "./PiePagina";

export default function PaginaLegal({ titulo, actualizado, children }) {
  return (
    <div className="font-sans text-tinta bg-white min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-10 flex-1`}>
        <article className="max-w-3xl mx-auto leading-relaxed text-tinta-media [&_h2]:font-display [&_h2]:text-tinta [&_h2]:text-xl [&_h2]:mt-8 [&_h2]:mb-2 [&_p]:my-3 [&_ul]:pl-5 [&_li]:my-1">
          {!LEGALES_REVISADOS && (
            <p className="rounded-lg border border-amber-200 bg-amber-50 text-amber-800 px-4 py-3 text-sm" role="note">
              Borrador pendiente de revisión legal. Este texto todavía no fue aprobado por la escuela.
            </p>
          )}
          <h1 className="font-display font-bold text-3xl text-tinta">{titulo}</h1>
          {actualizado && <p className="text-sm text-tinta-suave">Última actualización: {actualizado}</p>}
          {children}
        </article>
      </main>
      <PiePagina />
    </div>
  );
}
