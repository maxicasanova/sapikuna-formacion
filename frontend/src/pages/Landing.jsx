import { useState } from "react";
import { Link } from "react-router-dom";
import BotonWhatsapp from "../components/BotonWhatsapp";
import Encabezado from "../components/Encabezado";
import FormularioInteresada from "../components/FormularioInteresada";
import Modal, { ModalHeader } from "../components/Modal";
import PiePagina from "../components/PiePagina";
import { useEdicionPublica } from "../hooks/useEdicionPublica";
import { usePortada } from "../hooks/usePortada";
import { CLASES_BOTON_PRINCIPAL, CLASES_BOTON_SECUNDARIO } from "../styles/botones";
import { CLASES_TOCABLE, PAGE_CONTAINER } from "../styles/layout";
import { rangoMeses } from "../utils/formato";
import { describirPlan } from "../utils/planes";

// Los textos y fotos salen de la página del curso, que la escuela edita desde
// el panel. Una sección sin contenido no se muestra.

function BotonInscripcion({ edicion, className = CLASES_BOTON_PRINCIPAL, children = "Inscribirme" }) {
  if (!edicion) return null;
  if (!edicion.inscripcion_abierta) {
    // Cerrada: en vez del botón de inscripción, se anota en la lista de interesadas.
    return (
      <a href="#avisame" className={className}>
        Avisame cuando abra
      </a>
    );
  }
  return (
    <Link to={`/inscripcion/${edicion.slug}`} className={className}>
      {children}
    </Link>
  );
}

function Foto({ src, alt, className, placeholder }) {
  if (src) return <img src={src} alt={alt || ""} className={`${className} object-cover`} loading="lazy" />;
  return <div className={`${className} bg-arena-borde flex items-center justify-center text-sm text-tinta-suave`}>{placeholder}</div>;
}

const hay = (texto) => Boolean(texto && texto.trim());

export default function Landing() {
  const { portada, slug, cargando: cargandoPortada, error: errorPortada } = usePortada();
  const [pidiendoInfo, setPidiendoInfo] = useState(false);
  const { edicion, cargando: cargandoEdicion, error } = useEdicionPublica(slug);
  const p = portada?.pagina;
  const cargando = cargandoPortada || cargandoEdicion;
  const sinCohorte = !cargandoPortada && !errorPortada && !slug;

  const modalidad = p?.modalidad;
  const programa = p?.programa;
  const direccion = p?.direccion;
  const valores = p?.valores;
  const cierre = p?.cierre;
  const muestraModalidad = modalidad && (hay(modalidad.titulo) || modalidad.items.length > 0);
  const muestraPrograma = programa && (hay(programa.titulo) || programa.bloques.length > 0);
  const muestraDireccion = direccion && (hay(direccion.nombre) || direccion.parrafos.length > 0);

  return (
    <div className="font-sans text-tinta bg-white">
      <Encabezado />

      <section className={`${PAGE_CONTAINER} pt-14 pb-12 flex flex-wrap gap-12 items-center`}>
        <div className="flex-[1_1_480px] min-w-0 flex flex-col gap-5">
          {cargando && <p className="text-tinta-suave m-0">Cargando…</p>}
          {sinCohorte && (
            <>
              <h1 className="m-0 font-display font-bold text-4xl md:text-[52px] leading-[1.05]">{portada?.escuela.nombre ?? "Sapikuna"}</h1>
              <p className="m-0 text-lg text-tinta-media">Pronto anunciamos la próxima formación. Dejanos tu email y te avisamos.</p>
              <FormularioInteresada titulo="Avisame cuando abra la próxima formación" />
              <div className="flex flex-wrap gap-3">
                <BotonWhatsapp link={portada?.escuela.whatsapp_link} className={CLASES_BOTON_SECUNDARIO} />
                {portada?.escuela.email_contacto && (
                  <a href={`mailto:${portada.escuela.email_contacto}`} className={CLASES_BOTON_SECUNDARIO}>{portada.escuela.email_contacto}</a>
                )}
              </div>
            </>
          )}
          {edicion && (
            <>
              <span className="text-sm font-semibold text-cochinilla tracking-[0.04em]">
                {[p?.etiqueta, edicion.nombre.toUpperCase()].filter(hay).join(" · ")}
              </span>
              <h1 className="m-0 font-display font-bold text-4xl md:text-[52px] leading-[1.05]">{edicion.curso.nombre}</h1>
              {hay(edicion.curso.bajada) && <p className="m-0 text-lg leading-relaxed text-tinta-media">{edicion.curso.bajada}</p>}
              <div className="flex flex-wrap gap-2 text-sm">
                <span className="px-3 py-1.5 rounded-full bg-arena first-letter:uppercase">
                  {rangoMeses(edicion.fecha_inicio, edicion.fecha_fin)}
                </span>
                {(p?.chips ?? []).map((chip, i) => (
                  <span key={i} className="px-3 py-1.5 rounded-full bg-arena">{chip}</span>
                ))}
              </div>
              <div className="flex flex-wrap gap-3 mt-2">
                <BotonInscripcion edicion={edicion} />
                {/* Con la inscripción cerrada ya está "Avisame cuando abra", que cumple lo mismo. */}
                {edicion.inscripcion_abierta && (
                  <button type="button" onClick={() => setPidiendoInfo(true)} className={CLASES_BOTON_SECUNDARIO}>
                    Quiero recibir información
                  </button>
                )}
                {muestraPrograma && <a href="#programa" className={CLASES_BOTON_SECUNDARIO}>Ver el programa</a>}
                <BotonWhatsapp link={portada?.escuela.whatsapp_link} curso={edicion.curso.nombre} className={CLASES_BOTON_SECUNDARIO} />
              </div>
              {!edicion.inscripcion_abierta && (
                <span className="text-sm font-semibold text-tinta-suave">La inscripción todavía no está abierta</span>
              )}
              {!edicion.hay_lugar && edicion.inscripcion_abierta && (
                <span className="text-sm text-tinta-suave">El cupo está completo: si te inscribís quedás en lista de espera.</span>
              )}
            </>
          )}
          {errorPortada && <p className="text-cochinilla m-0">No pudimos cargar la página. Probá recargar en un rato.</p>}
          {error && slug && <p className="text-cochinilla m-0">No pudimos cargar la formación. Probá recargar la página.</p>}
        </div>
        <Foto
          src={p?.foto_portada}
          alt={p?.foto_portada_alt}
          className="flex-[1_1_420px] min-w-0 aspect-[4/3] rounded-xl"
          placeholder="Foto de un tapiz o del taller"
        />
      </section>

      {edicion && !edicion.inscripcion_abierta && (
        <section id="avisame" className={`${PAGE_CONTAINER} pt-4 scroll-mt-20`}>
          <FormularioInteresada />
        </section>
      )}

      {p?.credenciales.length > 0 && (
        <section className="bg-arena">
          <div className={`${PAGE_CONTAINER} py-7 grid gap-6 grid-cols-[repeat(auto-fit,minmax(240px,1fr))] text-sm leading-snug`}>
            {p.credenciales.map((c, i) => (
              <div key={i}>
                <strong className="block mb-1">{c.titulo}</strong>
                <span className="text-tinta-suave">{c.texto}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {muestraModalidad && (
        <section id="modalidad" className={`${PAGE_CONTAINER} pt-16`}>
          {hay(modalidad.titulo) && <h2 className="font-display font-bold text-3xl m-0">{modalidad.titulo}</h2>}
          {hay(modalidad.intro) && <p className="text-tinta-media mt-3 max-w-2xl">{modalidad.intro}</p>}
          <div className="grid gap-6 mt-8 grid-cols-[repeat(auto-fit,minmax(280px,1fr))]">
            {modalidad.items.map((item, i) => (
              <div key={i} className="rounded-xl border border-arena-borde p-6">
                <h3 className="font-display font-semibold text-xl m-0">{item.titulo}</h3>
                <p className="text-tinta-media mt-2 mb-0 leading-relaxed">{item.texto}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {muestraPrograma && (
        <section id="programa" className={`${PAGE_CONTAINER} pt-16`}>
          {hay(programa.titulo) && <h2 className="font-display font-bold text-3xl m-0">{programa.titulo}</h2>}
          {hay(programa.intro) && <p className="text-tinta-media mt-3 max-w-2xl">{programa.intro}</p>}
          <div className="grid gap-6 mt-8 grid-cols-[repeat(auto-fit,minmax(280px,1fr))]">
            {programa.bloques.map((b, i) => (
              <div key={i} className="rounded-xl bg-arena p-6">
                {hay(b.etiqueta) && <span className="text-xs font-semibold text-cochinilla tracking-[0.06em]">{b.etiqueta}</span>}
                <h3 className="font-display font-semibold text-xl mt-2 mb-3">{b.titulo}</h3>
                <ul className="m-0 pl-5 text-tinta-media leading-relaxed space-y-1">
                  {b.temas.map((tema, j) => <li key={j}>{tema}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      {muestraDireccion && (
        <section className={`${PAGE_CONTAINER} pt-16 flex flex-wrap gap-10 items-center`}>
          <Foto
            src={direccion.foto}
            alt={direccion.foto_alt || direccion.nombre}
            className="flex-[0_1_360px] min-w-[240px] aspect-square rounded-xl"
            placeholder="Retrato"
          />
          <div className="flex-[1_1_420px] min-w-0">
            {hay(direccion.etiqueta) && <span className="text-xs font-semibold text-cochinilla tracking-[0.06em]">{direccion.etiqueta}</span>}
            <h2 className="font-display font-bold text-3xl mt-2 mb-3">{direccion.nombre}</h2>
            {hay(direccion.cita) && (
              <blockquote className="m-0 mb-4 border-l-4 border-cochinilla pl-4 font-display text-xl leading-snug text-tinta">
                “{direccion.cita}”
              </blockquote>
            )}
            {direccion.parrafos.map((parrafo, i) => (
              <p key={i} className="text-tinta-media leading-relaxed">{parrafo}</p>
            ))}
            {direccion.distinciones?.length > 0 && (
              <>
                <h3 className="font-display font-semibold text-lg mt-6 mb-2">Reconocimientos</h3>
                <ul className="m-0 pl-5 text-sm text-tinta-media leading-relaxed space-y-1">
                  {direccion.distinciones.map((d, i) => <li key={i}>{d}</li>)}
                </ul>
              </>
            )}
            <Link to="/escuela" className={`${CLASES_TOCABLE} mt-4 font-semibold text-cochinilla no-underline hover:underline`}>
              Conocé la escuela →
            </Link>
          </div>
        </section>
      )}

      {edicion && (
        <section id="valores" className={`${PAGE_CONTAINER} pt-16`}>
          <h2 className="font-display font-bold text-3xl m-0">{hay(valores?.titulo) ? valores.titulo : "Valores e inscripción"}</h2>
          {hay(valores?.intro) && <p className="text-tinta-media mt-3">{valores.intro}</p>}
          <div className="grid gap-6 mt-8 grid-cols-[repeat(auto-fit,minmax(260px,1fr))]">
            {edicion.planes.map((plan) => {
              const texto = describirPlan(plan);
              return (
                <div key={plan.id} className="rounded-xl border border-arena-borde p-6 flex flex-col gap-2">
                  <span className="text-xs font-semibold text-cochinilla tracking-[0.06em]">{plan.nombre.toUpperCase()}</span>
                  <span className="font-display font-bold text-2xl">{texto.precio}</span>
                  <span className="text-sm text-tinta-suave flex-1">{texto.detalle}</span>
                </div>
              );
            })}
          </div>
          {hay(valores?.requisitos) && (
            <div className="mt-6 rounded-xl bg-arena p-5 text-sm leading-relaxed">{valores.requisitos}</div>
          )}
        </section>
      )}

      {edicion && hay(cierre?.titulo) && (
        <section className={`${PAGE_CONTAINER} pt-16`}>
          <div className="rounded-2xl bg-cochinilla text-white p-8 md:p-10 flex flex-wrap items-center justify-between gap-6">
            <div>
              <h2 className="font-display font-bold text-3xl m-0">{cierre.titulo}</h2>
              {hay(cierre.texto) && <p className="mt-2 mb-0 text-white/85">{cierre.texto}</p>}
            </div>
            <BotonInscripcion
              edicion={edicion}
              className="inline-flex items-center min-h-[48px] px-7 rounded-lg bg-white text-cochinilla font-semibold no-underline hover:bg-arena"
            />
          </div>
        </section>
      )}

      {pidiendoInfo && (
        <Modal onClose={() => setPidiendoInfo(false)} size="md" dataTestId="modal-informacion">
          <ModalHeader>
            <strong className="text-lg">Quiero recibir información</strong>
            <button type="button" onClick={() => setPidiendoInfo(false)} aria-label="Cerrar" className="text-2xl leading-none text-tinta-suave">×</button>
          </ModalHeader>
          <div className="px-5 py-4 overflow-y-auto">
            <FormularioInteresada titulo="Tus datos" motivo="informacion" sinBorde escuela={portada?.escuela.nombre || "la escuela"} />
          </div>
        </Modal>
      )}
      <PiePagina />
      {/* Espacio para que el botón flotante no tape el pie en el celular. */}
      {portada?.escuela.whatsapp_link && <div className="h-20 sm:h-0" aria-hidden="true" />}
      <BotonWhatsapp link={portada?.escuela.whatsapp_link} curso={edicion?.curso.nombre} flotante />
    </div>
  );
}
