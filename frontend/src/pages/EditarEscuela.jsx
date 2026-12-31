import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { paginaEscuelaApi } from "../api/oferta";
import { CLASES_INPUT } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import Seccion from "../components/configuracion/Seccion";
import CampoFoto from "../components/pagina/CampoFoto";
import CampoParrafos from "../components/pagina/CampoParrafos";
import CampoTexto from "../components/pagina/CampoTexto";
import CampoTituloTexto from "../components/pagina/CampoTituloTexto";
import ListaEditable from "../components/pagina/ListaEditable";
import PiePagina from "../components/PiePagina";
import { PAGE_CONTAINER } from "../styles/layout";
import { errorDe, hayErrorEn, listarErrores } from "../utils/erroresPagina";
import { mensajeDeError } from "../utils/formato";

/** Saca los renglones de la galería que quedaron sin completar, así un error se marca en el renglón que se ve. */
const sinVacios = (contenido) => ({
  ...contenido,
  galeria: {
    ...contenido.galeria,
    fotos: contenido.galeria.fotos.filter((f) => f.foto.trim()),
    videos: (contenido.galeria.videos ?? []).filter((v) => v.link.trim()),
  },
});

const NOMBRES = {
  titulo: "Título", bajada: "Bajada", foto_portada: "Foto principal", foto_portada_alt: "Descripción de la foto",
  historia: "Historia", parrafos: "párrafos", objetivos: "Objetivos", items: "elementos", lineas: "Líneas de acción",
  intro: "introducción", texto: "texto o detalle", trayectoria: "Recorrido", hitos: "hitos", anio: "año", galeria: "Galería",
  fotos: "fotos", foto: "foto", videos: "videos", link: "link", alt: "descripción", non_field_errors: "",
};

/** Textos y fotos de la página "La escuela" (permiso puede_editar_pagina). */
export default function EditarEscuela() {
  const [contenido, setContenido] = useState(null);
  const [errorCarga, setErrorCarga] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [errores, setErrores] = useState({});
  const [error, setError] = useState(null);
  const [guardado, setGuardado] = useState(false);
  const [version, setVersion] = useState(0); // remonta los campos con texto propio al recibir lo guardado
  const [invalido, setInvalido] = useState(false);

  useEffect(() => {
    paginaEscuelaApi
      .obtener()
      .then(({ data }) => {
        setContenido(data.contenido);
        setInvalido(Boolean(data.contenido_invalido));
      })
      .catch((e) => setErrorCarga(mensajeDeError(e)));
  }, []);

  function cambiar(camino, valor) {
    setGuardado(false);
    setContenido((actual) => {
      const copia = structuredClone(actual);
      let nodo = copia;
      camino.slice(0, -1).forEach((paso) => {
        nodo = nodo[paso];
      });
      nodo[camino.at(-1)] = valor;
      return copia;
    });
  }

  async function enviar(e) {
    e.preventDefault();
    setEnviando(true);
    setErrores({});
    setError(null);
    const aGuardar = sinVacios(contenido);
    setContenido(aGuardar);
    try {
      const { data } = await paginaEscuelaApi.guardar(aGuardar);
      setContenido(data.contenido);
      setVersion((v) => v + 1);
      setGuardado(true);
      setInvalido(false);
    } catch (err) {
      const porCampo = err?.response?.data?.errors;
      setErrores(porCampo || {});
      setError(porCampo ? "Revisá los campos marcados." : mensajeDeError(err, "No se pudo guardar."));
    } finally {
      setEnviando(false);
    }
  }

  const c = contenido;
  const lista = listarErrores(errores, NOMBRES);

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6 flex-1`}>
        <div>
          <h1 className="font-display font-bold text-3xl m-0">Página “La escuela”</h1>
          <p className="m-0 mt-1 text-sm text-tinta-suave">
            Historia, objetivos, recorrido y fotos del taller. Los cambios se ven apenas guardás. Una sección vacía no se muestra.{" "}
            <Link to="/escuela">Ver la página</Link>
          </p>
        </div>
        {errorCarga && <p className="m-0 text-cochinilla" role="alert">{errorCarga}</p>}
        {!c && !errorCarga && <p className="m-0 text-tinta-suave">Cargando…</p>}
        {invalido && (
          <p className="m-0 text-sm rounded-lg bg-amber-50 border border-amber-200 text-amber-800 p-3" role="alert">
            Lo que estaba guardado no se pudo leer, por eso el formulario aparece vacío. Si guardás ahora, se reemplaza.
            Avisá a quien mantiene la plataforma antes de hacerlo.
          </p>
        )}

        {c && (
          <form onSubmit={enviar} className="flex flex-col gap-6">
            <Seccion plegable titulo="Portada" conError={hayErrorEn(errores, "titulo", "bajada", "foto_portada", "foto_portada_alt")}>
              <CampoTexto max={150} etiqueta="Título" valor={c.titulo} onChange={(v) => cambiar(["titulo"], v)} error={errorDe(errores, "titulo")} />
              <CampoTexto max={500} etiqueta="Bajada" area valor={c.bajada} onChange={(v) => cambiar(["bajada"], v)} error={errorDe(errores, "bajada")} />
              <div className="grid gap-4 sm:grid-cols-2">
                <CampoFoto etiqueta="Foto principal" valor={c.foto_portada} onChange={(v) => cambiar(["foto_portada"], v)} error={errorDe(errores, "foto_portada")} />
                <CampoTexto max={200} etiqueta="Descripción de la foto (para lectores de pantalla)" valor={c.foto_portada_alt} onChange={(v) => cambiar(["foto_portada_alt"], v)} />
              </div>
            </Seccion>

            <Seccion plegable titulo="Historia" conError={hayErrorEn(errores, "historia")}>
              <CampoTexto max={150} etiqueta="Título" valor={c.historia.titulo} onChange={(v) => cambiar(["historia", "titulo"], v)} placeholder="Nuestra historia" />
              <CampoParrafos
                key={`historia-${version}`}
                etiqueta="Texto (un párrafo por línea en blanco)"
                parrafos={c.historia.parrafos}
                onChange={(v) => cambiar(["historia", "parrafos"], v)}
              />
            </Seccion>

            <Seccion plegable titulo="Objetivos" conError={hayErrorEn(errores, "objetivos")}>
              <CampoTexto max={150} etiqueta="Título" valor={c.objetivos.titulo} onChange={(v) => cambiar(["objetivos", "titulo"], v)} />
              <ListaEditable
                etiqueta="Objetivo"
                items={c.objetivos.items}
                maximo={10}
                nuevo={() => ""}
                onChange={(v) => cambiar(["objetivos", "items"], v)}
                renderItem={(item, set, i) => (
                  <textarea aria-label={`Objetivo ${i + 1}`} maxLength={500} className={`${CLASES_INPUT} min-h-[64px]`} value={item} onChange={(e) => set(e.target.value)} />
                )}
              />
            </Seccion>

            <Seccion plegable titulo="Líneas de acción" conError={hayErrorEn(errores, "lineas")}>
              <CampoTexto max={150} etiqueta="Título" valor={c.lineas.titulo} onChange={(v) => cambiar(["lineas", "titulo"], v)} />
              <CampoTexto max={1000} etiqueta="Introducción" area valor={c.lineas.intro} onChange={(v) => cambiar(["lineas", "intro"], v)} />
              <ListaEditable
                etiqueta="Línea"
                items={c.lineas.items}
                maximo={8}
                nuevo={() => ({ titulo: "", texto: "" })}
                onChange={(v) => cambiar(["lineas", "items"], v)}
                renderItem={(item, set) => <CampoTituloTexto item={item} onChange={set} textoLargo />}
              />
            </Seccion>

            <Seccion plegable titulo="Recorrido" conError={hayErrorEn(errores, "trayectoria")} descripcion="Muestras, proyectos y reconocimientos, del más viejo al más nuevo.">
              <CampoTexto max={150} etiqueta="Título" valor={c.trayectoria.titulo} onChange={(v) => cambiar(["trayectoria", "titulo"], v)} placeholder="Recorrido" />
              <ListaEditable
                etiqueta="Hito"
                items={c.trayectoria.hitos}
                maximo={40}
                textoAgregar="+ Agregar hito"
                nuevo={() => ({ anio: "", titulo: "", texto: "" })}
                onChange={(v) => cambiar(["trayectoria", "hitos"], v)}
                renderItem={(item, set) => (
                  <div className="rounded-lg border border-arena-borde p-3 grid gap-2 sm:grid-cols-[90px_1fr]">
                    <CampoTexto max={20} etiqueta="Año" valor={item.anio} onChange={(v) => set({ ...item, anio: v })} />
                    <CampoTexto max={150} etiqueta="Título" valor={item.titulo} onChange={(v) => set({ ...item, titulo: v })} />
                    <div className="sm:col-span-2">
                      <CampoTexto max={600} etiqueta="Detalle" valor={item.texto} onChange={(v) => set({ ...item, texto: v })} />
                    </div>
                  </div>
                )}
              />
            </Seccion>

            <Seccion plegable titulo="Galería" conError={hayErrorEn(errores, "galeria")} descripcion="Hasta 24 fotos y 12 videos de YouTube (públicos o “no listados”).">
              <CampoTexto max={150} etiqueta="Título" valor={c.galeria.titulo} onChange={(v) => cambiar(["galeria", "titulo"], v)} placeholder="Galería" />
              <ListaEditable
                etiqueta="Foto"
                items={c.galeria.fotos}
                maximo={24}
                textoAgregar="+ Agregar foto"
                nuevo={() => ({ foto: "", alt: "" })}
                onChange={(v) => cambiar(["galeria", "fotos"], v)}
                renderItem={(item, set, i) => (
                  <div className="rounded-lg border border-arena-borde p-3 grid gap-3 sm:grid-cols-2">
                    <CampoFoto
                      etiqueta={`Foto ${i + 1}`}
                      valor={item.foto}
                      onChange={(v) => set({ ...item, foto: v })}
                      error={errorDe(errores, "galeria", "fotos", i, "foto")}
                    />
                    <CampoTexto max={200} etiqueta="Descripción (se muestra debajo)" valor={item.alt} onChange={(v) => set({ ...item, alt: v })} />
                  </div>
                )}
              />
              <ListaEditable
                etiqueta="Video"
                items={c.galeria.videos ?? []}
                maximo={12}
                textoAgregar="+ Agregar video"
                nuevo={() => ({ link: "", titulo: "" })}
                onChange={(v) => cambiar(["galeria", "videos"], v)}
                renderItem={(item, set, i) => (
                  <div className="rounded-lg border border-arena-borde p-3 grid gap-3 sm:grid-cols-2">
                    <CampoTexto
                      max={300}
                      etiqueta={`Link de YouTube ${i + 1}`}
                      valor={item.link}
                      onChange={(v) => set({ ...item, link: v })}
                      placeholder="https://www.youtube.com/watch?v=…"
                      error={errorDe(errores, "galeria", "videos", i, "link")}
                    />
                    <CampoTexto max={150} etiqueta="Título del video" valor={item.titulo} onChange={(v) => set({ ...item, titulo: v })} />
                  </div>
                )}
              />
            </Seccion>

            <div className="sticky bottom-0 z-20 bg-fondo py-4 border-t border-arena-borde flex flex-wrap items-center gap-3">
              <button type="submit" disabled={enviando} className="px-5 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold disabled:opacity-60">
                {enviando ? "Guardando…" : "Guardar la página"}
              </button>
              {guardado && <span className="text-sm text-green-800" role="status">Guardado. Ya se ve en la página.</span>}
              {error && <span className="text-sm text-cochinilla" role="alert">{error}</span>}
              {lista.length > 0 && (
                <ul className="w-full m-0 pl-5 text-sm text-cochinilla">
                  {lista.map((linea) => <li key={linea}>{linea}</li>)}
                </ul>
              )}
            </div>
          </form>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
