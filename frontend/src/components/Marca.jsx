import { Link } from "react-router-dom";

export default function Marca() {
  return (
    <Link to="/" className="flex flex-col text-tinta no-underline hover:text-tinta">
      <span className="font-display font-bold text-[22px] tracking-[0.08em]">SAPIKUNA</span>
      <span className="invisible min-[360px]:visible text-xs text-tinta-suave">Taller &amp; Estudio Textil · Tucumán</span>
    </Link>
  );
}
