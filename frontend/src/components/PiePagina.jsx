import { Link } from "react-router-dom";
import { PAGE_CONTAINER } from "../styles/layout";

export default function PiePagina() {
  return (
    <footer className="border-t border-arena-borde mt-16 bg-white">
      <div className={`${PAGE_CONTAINER} py-8 flex flex-wrap items-center justify-between gap-4 text-sm text-tinta-suave`}>
        <span>Sapikuna — Taller &amp; Estudio Textil · San Miguel de Tucumán</span>
        <nav className="flex flex-wrap gap-5" aria-label="Información legal">
          <Link to="/privacidad" className="text-tinta-suave">Política de privacidad</Link>
          <Link to="/terminos" className="text-tinta-suave">Términos de la inscripción</Link>
          {/* Res. SCI 424/2020: acceso fácil y directo, en lugar destacado. */}
          <Link to="/arrepentimiento" className="font-semibold text-cochinilla">Botón de arrepentimiento</Link>
        </nav>
      </div>
    </footer>
  );
}
