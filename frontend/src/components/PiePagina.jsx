import { Link } from "react-router-dom";
import { CLASES_TOCABLE, PAGE_CONTAINER } from "../styles/layout";
import LinksInstagram from "./LinksInstagram";

export default function PiePagina() {
  return (
    <footer className="border-t border-arena-borde mt-16 bg-white">
      <div className={`${PAGE_CONTAINER} py-6 flex flex-wrap items-center justify-between gap-4 text-sm text-tinta-suave`}>
        <span>Sapikuna — Taller &amp; Estudio Textil · San Miguel de Tucumán</span>
        <div className="flex flex-wrap gap-x-5">
          <LinksInstagram className={`${CLASES_TOCABLE} text-tinta-suave`} />
        </div>
        <nav className="flex flex-wrap gap-x-5" aria-label="Información legal">
          <Link to="/privacidad" className={`${CLASES_TOCABLE} text-tinta-suave`}>Política de privacidad</Link>
          <Link to="/terminos" className={`${CLASES_TOCABLE} text-tinta-suave`}>Términos de la inscripción</Link>
          {/* Res. SCI 424/2020: acceso fácil y directo, en lugar destacado. */}
          <Link to="/arrepentimiento" className={`${CLASES_TOCABLE} font-semibold text-cochinilla`}>Botón de arrepentimiento</Link>
        </nav>
      </div>
    </footer>
  );
}
