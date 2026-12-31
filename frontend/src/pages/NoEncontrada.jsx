import { Link } from "react-router-dom";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";

export default function NoEncontrada() {
  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-16 flex-1 text-center`}>
        <h1 className="font-display font-bold text-3xl mt-0 mb-3">No encontramos esta página</h1>
        <p className="text-tinta-media mb-6">Puede que el link esté mal escrito o que la página ya no exista.</p>
        <Link to="/" className={CLASES_BOTON_PRINCIPAL}>Ir al inicio</Link>
      </main>
      <PiePagina />
    </div>
  );
}
