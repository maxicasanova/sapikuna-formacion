import { useRef, useState } from "react";
import { archivosApi, LIMITE_FOTO } from "../../api/archivos";
import { mensajeDeError } from "../../utils/formato";
import { CLASES_ACCION } from "../../styles/layout";
import { CLASES_INPUT } from "../Campo";

/** Foto de la página: se sube desde la compu (queda en la plataforma, no en
 * Drive) o, como alternativa, se pega un link https. */
export default function CampoFoto({ etiqueta, valor, onChange, error }) {
  const entrada = useRef(null);
  const [subiendo, setSubiendo] = useState(false);
  const [errorSubida, setErrorSubida] = useState(null);
  const [verLink, setVerLink] = useState(Boolean(valor) && valor.startsWith("https://"));
  // Texto propio del link: mientras se tipea todavía no empieza con https://.
  const [link, setLink] = useState(valor && !valor.startsWith("/") ? valor : "");

  async function alElegir(e) {
    const archivo = e.target.files?.[0];
    e.target.value = "";
    if (!archivo) return;
    setErrorSubida(null);
    if (archivo.size > LIMITE_FOTO) {
      setErrorSubida("La foto pesa más de 15 MB.");
      return;
    }
    setSubiendo(true);
    try {
      const { data } = await archivosApi.subirFoto(archivo);
      onChange(data.url);
      setLink("");
    } catch (err) {
      setErrorSubida(mensajeDeError(err, "No se pudo subir la foto."));
    } finally {
      setSubiendo(false);
    }
  }

  return (
    <fieldset className="flex flex-col gap-2 border-0 p-0 m-0">
      <legend className="text-sm font-medium mb-1.5">{etiqueta}</legend>
      <div className="flex flex-wrap items-center gap-3">
        {valor && (valor.startsWith("/") || valor.startsWith("https://")) ? (
          <img src={valor} alt="" className="w-28 h-20 rounded-lg object-cover border border-arena-borde" />
        ) : (
          <div className="w-28 h-20 rounded-lg bg-arena flex items-center justify-center text-xs text-tinta-suave">Sin foto</div>
        )}
        <input ref={entrada} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={alElegir} aria-label={`Archivo de ${etiqueta}`} />
        <button type="button" onClick={() => entrada.current?.click()} disabled={subiendo} className="px-3 min-h-11 sm:min-h-[40px] rounded-lg border border-arena-linea text-sm font-medium">
          {subiendo ? "Subiendo…" : valor ? "Cambiar foto" : "Subir foto"}
        </button>
        {valor && (
          <button
            type="button"
            onClick={() => {
              onChange("");
              setLink("");
            }}
            className={`${CLASES_ACCION} text-sm text-red-700 underline`}
          >
            Quitar
          </button>
        )}
        <button type="button" onClick={() => setVerLink(!verLink)} className={`${CLASES_ACCION} text-sm underline text-tinta-suave`}>
          {verLink ? "Ocultar link" : "Usar un link"}
        </button>
      </div>
      {verLink && (
        <input
          type="url"
          aria-label={`Link de ${etiqueta}`}
          maxLength={500}
          className={CLASES_INPUT}
          value={link}
          onChange={(e) => {
            setLink(e.target.value);
            onChange(e.target.value);
          }}
          placeholder="https://…"
        />
      )}
      <span className="text-xs text-tinta-suave">JPG o PNG de hasta 15 MB. Se achica sola y se le quitan los datos de ubicación. Después tocá "Guardar la página".</span>
      {(errorSubida || error) && <span className="text-sm text-cochinilla" role="alert">{errorSubida || error}</span>}
    </fieldset>
  );
}
