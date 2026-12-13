import Campo, { CLASES_INPUT } from "../Campo";

const AREA = `${CLASES_INPUT} min-h-[88px]`;

/** Campo de texto (una línea o área) de los editores de páginas. */
export default function CampoTexto({ etiqueta, valor, onChange, error, area, placeholder, tipo = "text", max }) {
  return (
    <Campo etiqueta={etiqueta} error={error}>
      {area ? (
        <textarea className={AREA} value={valor} maxLength={max} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} />
      ) : (
        <input type={tipo} className={CLASES_INPUT} value={valor} maxLength={max} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} />
      )}
    </Campo>
  );
}
