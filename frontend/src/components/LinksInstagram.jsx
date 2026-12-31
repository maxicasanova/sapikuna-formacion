import { useSitio } from "../context/SitioContext";

/** Cuentas de Instagram cargadas en Configuración. Sin ninguna, no dibuja nada. */
export default function LinksInstagram({ className = "" }) {
  const sitio = useSitio();
  const cuentas = [
    { link: sitio?.instagram_formacion, texto: "Instagram de la formación" },
    { link: sitio?.instagram_taller, texto: "Instagram del taller" },
  ].filter((c) => c.link);
  return cuentas.map((c) => (
    <a key={c.texto} href={c.link} target="_blank" rel="noopener noreferrer" className={className}>
      {c.texto}
    </a>
  ));
}
