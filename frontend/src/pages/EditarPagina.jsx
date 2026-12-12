import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { paginaApi } from "../api/oferta";
import Campo, { CLASES_INPUT } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import Seccion from "../components/configuracion/Seccion";
import ListaEditable from "../components/pagina/ListaEditable";
import PiePagina from "../components/PiePagina";
import { PAGE_CONTAINER } from "../styles/layout";
import { mensajeDeError } from "../utils/formato";

const AREA = `${CLASES_INPUT} min-h-[88px]`;

/** Error de un campo anidado: los errores del backend vienen con la misma forma que el contenido. */
function errorDe(errores, ...camino) {
  let actual = errores;
  for (const paso of camino) {
    if (actual == null) return null;
    actual = actual[paso];
  }
  if (Array.isArray(actual) && typeof actual[0] === "string") return actual[0];
  return null;
}

function Texto({ etiqueta, valor, onChange, error, area, placeholder, tipo = "text" }) {
  return (
    <Campo etiqueta={etiqueta} error={error}>
      {area ? (
        <textarea className={AREA} value={valor} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} />
      ) : (
        <input type={tipo} className={CLASES_INPUT} value={valor} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} />
      )}
    </Campo>
  );
}

function TituloTexto({ item, onChange, etiquetas = ["Título", "Texto"] }) {
  return (
    <div className="grid gap-2 sm:grid-cols-[1fr_2fr]">
      <Texto etiqueta={etiquetas[0]} valor={item.titulo} onChange={(v) => onChange({ ...item, titulo: v })} />
      <Texto etiqueta={etiquetas[1]} valor={item.texto} onChange={(v) => onChange({ ...item, texto: v })} />
    </div>
  );
}

/** Textos y fotos de la página principal (permiso puede_editar_pagina). */
export default function EditarPagina() {
  const [cursos, setCursos] = useState([]);
  const [cursoId, setCursoId] = useState(null);
  const [contenido, setContenido] = useState(null);
  const [errorCarga, setErrorCarga] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [errores, setErrores] = useState({}); // misma forma anidada que el contenido
  const [error, setError] = useState(null);
  const [guardado, setGuardado] = useState(false);

  useEffect(() => {
    paginaApi
      .cursos()
      .then(({ data }) => {
        setCursos(data);
        setCursoId((data.find((c) => c.destacado) ?? data[0])?.id ?? null);
      })
      .catch((e) => setErrorCarga(mensajeDeError(e)));
  }, []);

  useEffect(() => {
    if (!cursoId) return;
    setContenido(null);
    paginaApi
      .obtener(cursoId)
      .then(({ data }) => setContenido(data.contenido))
      .catch((e) => setErrorCarga(mensajeDeError(e)));
  }, [cursoId]);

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
    try {
      const { data } = await paginaApi.guardar(cursoId, contenido);
      setContenido(data.contenido);
      setGuardado(true);
    } catch (err) {
      const porCampo = err?.response?.data?.errors;
      setErrores(porCampo || {});
      setError(porCampo ? "Revisá los campos marcados." : mensajeDeError(err, "No se pudo guardar."));
    } finally {
      setEnviando(false);
    }
  }

  const curso = cursos.find((c) => c.id === cursoId);
  const c = contenido;

  return (
    <div className="font-sans text-tinta bg-[#FAF8F5] min-h-screen flex flex-col">
      <Encabezado />
      <main className={`${PAGE_CONTAINER} py-8 flex flex-col gap-6 flex-1`}>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display font-bold text-3xl m-0">Página principal</h1>
            <p className="m-0 mt-1 text-sm text-tinta-suave">
              Los cambios se ven apenas guardás. Una sección vacía no se muestra.{" "}
              {curso?.destacado && <Link to="/">Ver la página</Link>}
            </p>
          </div>
          {cursos.length > 1 && (
            <select aria-label="Formación" className={CLASES_INPUT} value={cursoId ?? ""} onChange={(e) => setCursoId(Number(e.target.value))}>
              {cursos.map((x) => <option key={x.id} value={x.id}>{x.nombre}</option>)}
            </select>
          )}
        </div>
        {errorCarga && <p className="m-0 text-cochinilla" role="alert">{errorCarga}</p>}
        {curso && !curso.destacado && (
          <p className="m-0 text-sm rounded-lg bg-arena p-3">
            Esta formación no es la que muestra la página principal. Para mostrarla, elegí su cohorte en Configuración → "Mostrar en la página principal".
          </p>
        )}

        {c && (
          <form onSubmit={enviar} className="flex flex-col gap-6">
            <Seccion titulo="Portada" descripcion="El nombre y la bajada de la formación se cambian en Configuración.">
              <div className="grid gap-4 sm:grid-cols-2">
                <Texto etiqueta="Etiqueta (arriba del título)" valor={c.etiqueta} onChange={(v) => cambiar(["etiqueta"], v)} error={errorDe(errores, "etiqueta")} placeholder="DIPLOMATURA" />
                <Texto etiqueta="Link de la foto de portada (https)" tipo="url" valor={c.foto_portada} onChange={(v) => cambiar(["foto_portada"], v)} error={errorDe(errores, "foto_portada")} />
                <Texto etiqueta="Descripción de la foto (para lectores de pantalla)" valor={c.foto_portada_alt} onChange={(v) => cambiar(["foto_portada_alt"], v)} />
              </div>
              <ListaEditable
                etiqueta="Destacados"
                items={c.chips}
                maximo={6}
                nuevo={() => ""}
                onChange={(v) => cambiar(["chips"], v)}
                renderItem={(item, set, i) => (
                  <input aria-label={`Destacado ${i + 1}`} className={CLASES_INPUT} value={item} onChange={(e) => set(e.target.value)} />
                )}
              />
            </Seccion>

            <Seccion titulo="Credenciales" descripcion="La franja de avales y reconocimientos.">
              <ListaEditable
                etiqueta="Credencial"
                items={c.credenciales}
                maximo={8}
                nuevo={() => ({ titulo: "", texto: "" })}
                onChange={(v) => cambiar(["credenciales"], v)}
                renderItem={(item, set) => <TituloTexto item={item} onChange={set} />}
              />
            </Seccion>

            <Seccion titulo="Cómo se cursa">
              <Texto etiqueta="Título" valor={c.modalidad.titulo} onChange={(v) => cambiar(["modalidad", "titulo"], v)} />
              <Texto etiqueta="Introducción" area valor={c.modalidad.intro} onChange={(v) => cambiar(["modalidad", "intro"], v)} />
              <ListaEditable
                etiqueta="Modalidad"
                items={c.modalidad.items}
                maximo={8}
                nuevo={() => ({ titulo: "", texto: "" })}
                onChange={(v) => cambiar(["modalidad", "items"], v)}
                renderItem={(item, set) => <TituloTexto item={item} onChange={set} />}
              />
            </Seccion>

            <Seccion titulo="Programa">
              <Texto etiqueta="Título" valor={c.programa.titulo} onChange={(v) => cambiar(["programa", "titulo"], v)} />
              <Texto etiqueta="Introducción" area valor={c.programa.intro} onChange={(v) => cambiar(["programa", "intro"], v)} />
              <ListaEditable
                etiqueta="Cátedra"
                items={c.programa.bloques}
                maximo={12}
                textoAgregar="+ Agregar cátedra"
                nuevo={() => ({ etiqueta: "", titulo: "", temas: [] })}
                onChange={(v) => cambiar(["programa", "bloques"], v)}
                renderItem={(item, set) => (
                  <div className="rounded-lg border border-arena-borde p-3 flex flex-col gap-2">
                    <div className="grid gap-2 sm:grid-cols-[1fr_2fr]">
                      <Texto etiqueta="Etiqueta" valor={item.etiqueta} onChange={(v) => set({ ...item, etiqueta: v })} placeholder="CÁTEDRA A" />
                      <Texto etiqueta="Nombre" valor={item.titulo} onChange={(v) => set({ ...item, titulo: v })} />
                    </div>
                    <Texto
                      etiqueta="Temas (uno por línea)"
                      area
                      valor={item.temas.join("\n")}
                      onChange={(v) => set({ ...item, temas: v.split("\n") })}
                    />
                  </div>
                )}
              />
            </Seccion>

            <Seccion titulo="Dirección académica">
              <div className="grid gap-4 sm:grid-cols-2">
                <Texto etiqueta="Etiqueta" valor={c.direccion.etiqueta} onChange={(v) => cambiar(["direccion", "etiqueta"], v)} placeholder="DIRECCIÓN ACADÉMICA" />
                <Texto etiqueta="Nombre" valor={c.direccion.nombre} onChange={(v) => cambiar(["direccion", "nombre"], v)} />
                <Texto etiqueta="Link del retrato (https)" tipo="url" valor={c.direccion.foto} onChange={(v) => cambiar(["direccion", "foto"], v)} error={errorDe(errores, "direccion", "foto")} />
                <Texto etiqueta="Descripción del retrato" valor={c.direccion.foto_alt} onChange={(v) => cambiar(["direccion", "foto_alt"], v)} />
              </div>
              <Texto
                etiqueta="Biografía (un párrafo por línea en blanco)"
                area
                valor={c.direccion.parrafos.join("\n\n")}
                onChange={(v) => cambiar(["direccion", "parrafos"], v.split(/\n\s*\n/))}
              />
            </Seccion>

            <Seccion titulo="Valores e inscripción" descripcion="Los precios salen de los planes de pago (Configuración).">
              <Texto etiqueta="Título" valor={c.valores.titulo} onChange={(v) => cambiar(["valores", "titulo"], v)} />
              <Texto etiqueta="Introducción" area valor={c.valores.intro} onChange={(v) => cambiar(["valores", "intro"], v)} />
              <Texto etiqueta="Requisitos para cursar" area valor={c.valores.requisitos} onChange={(v) => cambiar(["valores", "requisitos"], v)} />
            </Seccion>

            <Seccion titulo="Cierre" descripcion="El recuadro final con el botón de inscripción.">
              <Texto etiqueta="Título" valor={c.cierre.titulo} onChange={(v) => cambiar(["cierre", "titulo"], v)} />
              <Texto etiqueta="Texto" valor={c.cierre.texto} onChange={(v) => cambiar(["cierre", "texto"], v)} />
            </Seccion>

            <div className="sticky bottom-0 z-20 bg-[#FAF8F5] py-4 border-t border-arena-borde flex flex-wrap items-center gap-3">
              <button type="submit" disabled={enviando} className="px-5 min-h-[44px] rounded-lg bg-cochinilla text-white font-semibold disabled:opacity-60">
                {enviando ? "Guardando…" : "Guardar la página"}
              </button>
              {guardado && <span className="text-sm text-green-700" role="status">Guardado. Ya se ve en la página.</span>}
              {error && <span className="text-sm text-cochinilla" role="alert">{error}</span>}
            </div>
          </form>
        )}
      </main>
      <PiePagina />
    </div>
  );
}
