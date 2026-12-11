import { PAGE_CONTAINER } from "../styles/layout";

// Placeholder del bloque 1. La página de la diplomatura llega en el bloque 7.
export default function Inicio() {
  return (
    <main className={`${PAGE_CONTAINER} py-24`}>
      <p className="text-sm font-semibold tracking-wide text-cochinilla">SAPIKUNA — TALLER &amp; ESTUDIO TEXTIL</p>
      <h1 className="mt-3 font-display text-5xl font-bold">Sapikuna Formación</h1>
      <p className="mt-4 max-w-xl text-lg text-tinta-media">La plataforma está en construcción.</p>
    </main>
  );
}
