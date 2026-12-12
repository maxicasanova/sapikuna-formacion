import { Link } from "react-router-dom";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { EDICION_DESTACADA } from "../config/sitio";
import { useEdicionPublica } from "../hooks/useEdicionPublica";
import { CLASES_BOTON_PRINCIPAL, CLASES_BOTON_SECUNDARIO } from "../styles/botones";
import { PAGE_CONTAINER } from "../styles/layout";
import { rangoMeses } from "../utils/formato";
import { describirPlan } from "../utils/planes";

const CREDENCIALES = [
  ["Interés Cultural", "Declarado por el Ente Cultural de Tucumán (Res. N.º 1739/01 ECT)"],
  ["Sello Marca Tucumán", "Distinción del IDEP sostenida desde 2018"],
  ["Desde 2010", "Taller de telar con alumnas de todo el país y del exterior"],
  ["Aval internacional", "Carta de aval de L'Isola Felice (Italia), IAAL y UMPPL"],
];

const MODALIDADES = [
  ["Encuentros presenciales", "Seminarios intensivos de taller en San Miguel de Tucumán, para trabajar en el telar con acompañamiento directo."],
  ["Clases sincrónicas virtuales", "Clases teóricas en vivo por videollamada. Quedan grabadas en tu campus para verlas cuando quieras."],
  ["Seguimiento asincrónico", "Tutorías, material y entregas de tus muestrarios desde la plataforma, con devolución de las docentes."],
];

const CATEDRAS = [
  ["CÁTEDRA A", "Taller proyectual y técnicas", [
    "Física de la tensión, densidad e interrelación de fibras",
    "Tejido balanceado, faz de trama y faz de urdimbre",
    "Urdido, montaje y control de bordes en bastidores",
  ]],
  ["CÁTEDRA B", "Historia, antropología e identidad", [
    "Vocabulario textil del NOA y del Abya Yala",
    "El textil como hecho cultural; historia del telar en Latinoamérica",
    "Trama vincular: el vínculo persona-telar y el valor del proceso",
  ]],
  ["CÁTEDRA C", "Morfología, tecnología y gestión", [
    "Fibras naturales: lana de oveja, algodón y llama",
    "Alfabetización visual: punto, línea, plano y textura",
    "Diseño técnico y ficha técnica de urdido",
  ]],
];

function BotonInscripcion({ edicion, className = CLASES_BOTON_PRINCIPAL, children = "Inscribirme" }) {
  if (edicion && !edicion.inscripcion_abierta) {
    return <span className="text-sm font-semibold text-tinta-suave">La inscripción todavía no está abierta</span>;
  }
  return (
    <Link to={`/inscripcion/${EDICION_DESTACADA}`} className={className}>
      {children}
    </Link>
  );
}

export default function Landing() {
  const { edicion, cargando, error } = useEdicionPublica(EDICION_DESTACADA);
  const titulo = edicion?.curso.nombre ?? "Diplomatura en Formación Integral en Telar";

  return (
    <div className="font-sans text-tinta bg-white">
      <Encabezado>
        <a href="#programa" className="text-tinta no-underline">Programa</a>
        <a href="#modalidad" className="text-tinta no-underline">Modalidad</a>
        <a href="#valores" className="text-tinta no-underline">Valores</a>
      </Encabezado>

      <section className={`${PAGE_CONTAINER} pt-14 pb-12 flex flex-wrap gap-12 items-center`}>
        <div className="flex-[1_1_480px] min-w-0 flex flex-col gap-5">
          <span className="text-sm font-semibold text-cochinilla tracking-[0.04em]">
            DIPLOMATURA · {edicion ? edicion.nombre.toUpperCase() : "INICIO ABRIL 2027"}
          </span>
          <h1 className="m-0 font-display font-bold text-4xl md:text-[52px] leading-[1.05]">{titulo}</h1>
          <p className="m-0 text-lg leading-relaxed text-tinta-media">
            {edicion?.curso.bajada ||
              "Un año para aprender el oficio del telar desde la técnica, la historia y el vínculo, con la dirección pedagógica de la Prof. Marisa Taborelli."}
          </p>
          <div className="flex flex-wrap gap-2 text-sm">
            {edicion && (
              <span className="px-3 py-1.5 rounded-full bg-arena first-letter:uppercase">
                {rangoMeses(edicion.fecha_inicio, edicion.fecha_fin)}
              </span>
            )}
            <span className="px-3 py-1.5 rounded-full bg-arena">Híbrida: presencial + virtual</span>
            <span className="px-3 py-1.5 rounded-full bg-arena">Sin conocimientos previos</span>
          </div>
          <div className="flex flex-wrap gap-3 mt-2">
            <BotonInscripcion edicion={edicion} />
            <a href="#programa" className={CLASES_BOTON_SECUNDARIO}>Ver el programa</a>
          </div>
          {edicion && !edicion.hay_lugar && edicion.inscripcion_abierta && (
            <span className="text-sm text-tinta-suave">
              El cupo está completo: si te inscribís quedás en lista de espera.
            </span>
          )}
        </div>
        <div className="flex-[1_1_420px] min-w-0 aspect-[4/3] rounded-xl bg-[#EFE6DA] flex items-center justify-center text-sm text-tinta-suave">
          Foto de un tapiz o del taller
        </div>
      </section>

      <section className="bg-arena">
        <div className={`${PAGE_CONTAINER} py-7 grid gap-6 grid-cols-[repeat(auto-fit,minmax(240px,1fr))] text-sm leading-snug`}>
          {CREDENCIALES.map(([titulo, texto]) => (
            <div key={titulo}>
              <strong className="block mb-1">{titulo}</strong>
              <span className="text-tinta-suave">{texto}</span>
            </div>
          ))}
        </div>
      </section>

      <section id="modalidad" className={`${PAGE_CONTAINER} pt-16`}>
        <h2 className="font-display font-bold text-3xl m-0">Cómo se cursa</h2>
        <p className="text-tinta-media mt-3 max-w-2xl">
          La práctica del telar necesita tiempo y acompañamiento: por eso la cursada combina tres formas de encuentro.
        </p>
        <div className="grid gap-6 mt-8 grid-cols-[repeat(auto-fit,minmax(280px,1fr))]">
          {MODALIDADES.map(([titulo, texto]) => (
            <div key={titulo} className="rounded-xl border border-arena-borde p-6">
              <h3 className="font-display font-semibold text-xl m-0">{titulo}</h3>
              <p className="text-tinta-media mt-2 mb-0 leading-relaxed">{texto}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="programa" className={`${PAGE_CONTAINER} pt-16`}>
        <h2 className="font-display font-bold text-3xl m-0">Qué vas a aprender</h2>
        <p className="text-tinta-media mt-3 max-w-2xl">
          Generalidades del telar: la palabra, la materia y el vínculo. Tres cátedras que dialogan entre sí, dictadas por especialistas en cada campo.
        </p>
        <div className="grid gap-6 mt-8 grid-cols-[repeat(auto-fit,minmax(280px,1fr))]">
          {CATEDRAS.map(([etiqueta, titulo, temas]) => (
            <div key={etiqueta} className="rounded-xl bg-arena p-6">
              <span className="text-xs font-semibold text-cochinilla tracking-[0.06em]">{etiqueta}</span>
              <h3 className="font-display font-semibold text-xl mt-2 mb-3">{titulo}</h3>
              <ul className="m-0 pl-5 text-tinta-media leading-relaxed space-y-1">
                {temas.map((tema) => <li key={tema}>{tema}</li>)}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section className={`${PAGE_CONTAINER} pt-16 flex flex-wrap gap-10 items-center`}>
        <div className="flex-[0_1_360px] min-w-[240px] aspect-square rounded-xl bg-[#EFE6DA] flex items-center justify-center text-sm text-tinta-suave">
          Retrato de Marisa
        </div>
        <div className="flex-[1_1_420px] min-w-0">
          <span className="text-xs font-semibold text-cochinilla tracking-[0.06em]">DIRECCIÓN ACADÉMICA</span>
          <h2 className="font-display font-bold text-3xl mt-2 mb-3">Prof. Marisa Taborelli</h2>
          <p className="text-tinta-media leading-relaxed">
            Docente, psicóloga social y artista textil. Fundó el taller Sapikuna en 2010 para enseñar, difundir y rescatar el arte textil de la región, y resignificarlo desde un lenguaje contemporáneo.
          </p>
          <p className="text-tinta-media leading-relaxed">
            Autora del "Manual de Tapiz en Telar" (2013) y de "La Práctica Textil" (2022). Co-organizadora del Encuentro de Arte Textil de Buenos Aires.
          </p>
        </div>
      </section>

      <section id="valores" className={`${PAGE_CONTAINER} pt-16`}>
        <h2 className="font-display font-bold text-3xl m-0">Valores e inscripción</h2>
        <p className="text-tinta-media mt-3">
          Elegí cómo pagar. Podés abonar con Mercado Pago, con tarjeta, débito o dinero en cuenta.
        </p>
        {cargando && <p className="text-tinta-suave mt-6">Cargando valores…</p>}
        {error && <p className="text-cochinilla mt-6">No pudimos cargar los valores. Probá recargar la página.</p>}
        {edicion && (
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
        )}
        <div className="mt-6 rounded-xl bg-arena p-5 text-sm leading-relaxed">
          <strong>Para cursar necesitás:</strong> conexión a internet, una computadora con cámara y micrófono, manejo básico de videollamadas y YouTube, y poder asistir a los encuentros presenciales en San Miguel de Tucumán.
        </div>
      </section>

      <section className={`${PAGE_CONTAINER} pt-16`}>
        <div className="rounded-2xl bg-cochinilla text-white p-8 md:p-10 flex flex-wrap items-center justify-between gap-6">
          <div>
            <h2 className="font-display font-bold text-3xl m-0">Reservá tu lugar en la cohorte 2027</h2>
            <p className="mt-2 mb-0 text-white/85">Las clases empiezan en abril. La inscripción se confirma con el primer pago.</p>
          </div>
          <BotonInscripcion
            edicion={edicion}
            className="inline-flex items-center min-h-[48px] px-7 rounded-lg bg-white text-cochinilla font-semibold no-underline hover:bg-arena"
          />
        </div>
      </section>

      <PiePagina />
    </div>
  );
}
