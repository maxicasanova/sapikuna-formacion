import CampoTexto from "./CampoTexto";

/** Par título + texto (credenciales, modalidades, líneas de acción). */
export default function CampoTituloTexto({ item, onChange, etiquetas = ["Título", "Texto"], textoLargo = false }) {
  return (
    <div className="grid gap-2 sm:grid-cols-[1fr_2fr]">
      <CampoTexto max={120} etiqueta={etiquetas[0]} valor={item.titulo} onChange={(v) => onChange({ ...item, titulo: v })} />
      <CampoTexto max={600} etiqueta={etiquetas[1]} area={textoLargo} valor={item.texto} onChange={(v) => onChange({ ...item, texto: v })} />
    </div>
  );
}
