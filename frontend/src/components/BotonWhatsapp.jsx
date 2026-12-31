/** Consultas por WhatsApp al número de la escuela (si está cargado en Configuración). */
export function linkWhatsapp(link, curso) {
  if (!link) return null;
  const texto = curso ? `Hola! Quería hacer una consulta sobre ${curso}.` : "Hola! Quería hacer una consulta.";
  return `${link}?text=${encodeURIComponent(texto)}`;
}

export default function BotonWhatsapp({ link, curso, flotante = false, className = "" }) {
  const href = linkWhatsapp(link, curso);
  if (!href) return null;
  if (flotante) {
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        aria-label="Consultar por WhatsApp"
        className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 min-h-[52px] px-5 rounded-full bg-[#25D366] text-white font-semibold shadow-lg no-underline hover:text-white"
      >
        WhatsApp
      </a>
    );
  }
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className={className}>
      Consultar por WhatsApp
    </a>
  );
}
