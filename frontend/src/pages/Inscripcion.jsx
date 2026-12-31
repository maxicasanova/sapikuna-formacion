import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { inscripcionesApi } from "../api/inscripciones";
import Campo, { CLASES_INPUT, REGLAS_CONTRASENA } from "../components/Campo";
import Encabezado from "../components/Encabezado";
import PiePagina from "../components/PiePagina";
import { useAuth } from "../context/AuthContext";
import { useEdicionPublica } from "../hooks/useEdicionPublica";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";
import { navegarAfuera } from "../utils/navegacion";
import { CLASES_CASILLA, CLASES_TOCABLE, CLASES_TOCABLE_EN_TEXTO, PAGE_CONTAINER } from "../styles/layout";
import { erroresPorCampo, mensajeDeError, rangoMeses } from "../utils/formato";
import { MODALIDAD_CORTA } from "../utils/modalidades";
import { PAISES } from "../utils/paises";
import { describirPlan } from "../utils/planes";


const EXPERIENCIAS = [
  ["ninguna", "No, empiezo de cero"],
  ["algo", "Sí, algo de práctica"],
  ["mucha", "Sí, tejo hace años"],
];

const ORIGENES = [
  ["", "Elegí una opción"],
  ["instagram", "Instagram"],
  ["youtube", "YouTube"],
  ["recomendacion", "Una alumna o conocida"],
  ["otro", "Otro"],
];

function Paso({ numero, titulo, children }) {
  return (
    <section className="rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-5">
      <div className="flex items-center gap-3">
        <span className="w-8 h-8 rounded-full bg-cochinilla text-white flex items-center justify-center font-semibold">{numero}</span>
        <h2 className="font-display font-semibold text-xl m-0">{titulo}</h2>
      </div>
      {children}
    </section>
  );
}

function PasoCuenta({ cuenta, setCuenta, modo, setModo, errores }) {
  const cambiar = (campo) => (e) => setCuenta({ ...cuenta, [campo]: e.target.value });
  return (
    <Paso numero={1} titulo="Tu cuenta">
      <p className="m-0 text-sm text-tinta-suave">
        {modo === "registro" ? (
          <>¿Ya tenés cuenta? <button type="button" className={`${CLASES_TOCABLE_EN_TEXTO} text-cochinilla underline`} onClick={() => setModo("login")}>Iniciá sesión</button></>
        ) : (
          <>¿Primera vez? <button type="button" className={`${CLASES_TOCABLE_EN_TEXTO} text-cochinilla underline`} onClick={() => setModo("registro")}>Creá tu cuenta</button></>
        )}
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        {modo === "registro" && (
          <>
            <Campo etiqueta="Nombre" error={errores.first_name}>
              <input className={CLASES_INPUT} value={cuenta.first_name} onChange={cambiar("first_name")} autoComplete="given-name" required />
            </Campo>
            <Campo etiqueta="Apellido" error={errores.last_name}>
              <input className={CLASES_INPUT} value={cuenta.last_name} onChange={cambiar("last_name")} autoComplete="family-name" required />
            </Campo>
          </>
        )}
        <Campo etiqueta="Email" error={errores.email}>
          <input type="email" className={CLASES_INPUT} value={cuenta.email} onChange={cambiar("email")} autoComplete="email" required />
        </Campo>
        <Campo etiqueta="Contraseña" error={errores.password} ayuda={modo === "registro" ? REGLAS_CONTRASENA : null}>
          <input
            type="password"
            className={CLASES_INPUT}
            value={cuenta.password}
            onChange={cambiar("password")}
            autoComplete={modo === "registro" ? "new-password" : "current-password"}
            required
          />
        </Campo>
        {modo === "login" && (
          <Link to="/olvide-contrasena" className="text-sm self-end sm:col-span-2">Olvidé mi contraseña</Link>
        )}
      </div>
    </Paso>
  );
}

export default function Inscripcion() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const { usuario, cargando: cargandoSesion, login, registro } = useAuth();
  const { edicion, cargando, error } = useEdicionPublica(slug);

  const [modo, setModo] = useState("registro");
  const [cuenta, setCuenta] = useState({ first_name: "", last_name: "", email: "", password: "" });
  const [datos, setDatos] = useState({
    documento: "",
    telefono: "",
    pais: "Argentina",
    provincia_ciudad: "",
    experiencia_previa: "ninguna",
    como_nos_conocio: "",
  });
  const [planId, setPlanId] = useState(null);
  const [acepta, setAcepta] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [errorGeneral, setErrorGeneral] = useState(null);
  const [errores, setErrores] = useState({});

  useEffect(() => {
    if (edicion?.planes.length && planId === null) setPlanId(edicion.planes[0].id);
  }, [edicion, planId]);

  const plan = useMemo(() => edicion?.planes.find((p) => p.id === planId), [edicion, planId]);
  const cambiarDato = (campo) => (e) => setDatos({ ...datos, [campo]: e.target.value });

  async function enviar(evento) {
    evento.preventDefault();
    setErrorGeneral(null);
    setErrores({});
    if (!acepta) {
      setErrorGeneral("Para inscribirte tenés que aceptar los términos y la política de privacidad.");
      return;
    }
    setEnviando(true);
    try {
      if (!usuario) {
        try {
          if (modo === "registro") await registro(cuenta);
          else await login(cuenta.email, cuenta.password);
        } catch (e) {
          setErrores(erroresPorCampo(e));
          setErrorGeneral(mensajeDeError(e, "No pudimos crear tu cuenta."));
          return;
        }
      }
      const { data } = await inscripcionesApi.crear({
        edicion: edicion.id,
        plan: planId,
        ...datos,
        acepta_terminos: acepta,
      });
      if (data.estado === "pendiente_pago" && data.checkout_url) {
        // Sale a Mercado Pago. La confirmación llega solo por webhook; la vuelta
        // aterriza en /inscripciones/:id/resultado, que consulta el estado real.
        navegarAfuera(data.checkout_url);
        return;
      }
      navigate(`/inscripciones/${data.id}/resultado`);
    } catch (e) {
      setErrores(erroresPorCampo(e));
      if (e?.response?.data?.code === "inscripcion_existente") {
        setErrorGeneral("inscripcion_existente");
      } else {
        setErrorGeneral(mensajeDeError(e));
      }
    } finally {
      setEnviando(false);
    }
  }

  if (cargando || cargandoSesion) {
    return <p className={`${PAGE_CONTAINER} py-16 text-tinta-suave`}>Cargando…</p>;
  }
  if (error && error.response?.status !== 404) {
    return (
      <p className={`${PAGE_CONTAINER} py-16`} role="alert">
        No pudimos cargar esta formación. Revisá tu conexión y recargá la página.
      </p>
    );
  }
  if (error || !edicion) {
    return <p className={`${PAGE_CONTAINER} py-16`}>No encontramos esta formación. <Link to="/">Volver al inicio</Link></p>;
  }

  const textoPlan = plan ? describirPlan(plan) : null;

  return (
    <div className="font-sans text-tinta bg-fondo min-h-screen">
      <Encabezado />
      <div className={`${PAGE_CONTAINER} py-10`}>
        <Link to="/" className={`${CLASES_TOCABLE} text-sm`}>← Volver al inicio</Link>
        <h1 className="font-display font-bold text-4xl mt-3 mb-1">Inscripción</h1>
        <p className="text-tinta-suave m-0">{edicion.curso.nombre} · {edicion.nombre}</p>

        {!edicion.inscripcion_abierta ? (
          <p className="mt-8 rounded-xl bg-arena p-5">
            La inscripción a esta cohorte todavía no está abierta. Escribinos a {edicion.escuela.email_contacto} y te avisamos.
          </p>
        ) : (
          <form onSubmit={enviar} className="mt-8 flex flex-wrap gap-8 items-start" noValidate>
            <div className="flex-[1_1_560px] min-w-0 flex flex-col gap-6">
              {!usuario && (
                <PasoCuenta cuenta={cuenta} setCuenta={setCuenta} modo={modo} setModo={setModo} errores={errores} />
              )}
              <Paso numero={usuario ? 1 : 2} titulo="Tus datos">
                <div className="grid gap-4 sm:grid-cols-2">
                  <Campo etiqueta="DNI o pasaporte" error={errores.documento}>
                    <input className={CLASES_INPUT} value={datos.documento} onChange={cambiarDato("documento")} required />
                  </Campo>
                  <Campo etiqueta="Teléfono (WhatsApp)" error={errores.telefono}>
                    <input type="tel" className={CLASES_INPUT} value={datos.telefono} onChange={cambiarDato("telefono")} placeholder="+54 9 381 …" autoComplete="tel" required />
                  </Campo>
                  <Campo etiqueta="País" error={errores.pais}>
                    <select className={CLASES_INPUT} value={datos.pais} onChange={cambiarDato("pais")}>
                      {PAISES.map((p) => <option key={p}>{p}</option>)}
                    </select>
                  </Campo>
                  <Campo etiqueta="Provincia o ciudad" error={errores.provincia_ciudad}>
                    <input className={CLASES_INPUT} value={datos.provincia_ciudad} onChange={cambiarDato("provincia_ciudad")} />
                  </Campo>
                  <Campo etiqueta="¿Tenés experiencia en telar?">
                    <select className={CLASES_INPUT} value={datos.experiencia_previa} onChange={cambiarDato("experiencia_previa")}>
                      {EXPERIENCIAS.map(([valor, texto]) => <option key={valor} value={valor}>{texto}</option>)}
                    </select>
                  </Campo>
                  <Campo etiqueta="¿Cómo nos conociste?">
                    <select className={CLASES_INPUT} value={datos.como_nos_conocio} onChange={cambiarDato("como_nos_conocio")}>
                      {ORIGENES.map(([valor, texto]) => <option key={valor} value={valor}>{texto}</option>)}
                    </select>
                  </Campo>
                </div>
              </Paso>
              <Paso numero={usuario ? 2 : 3} titulo="Cómo querés pagar">
                <div className="flex flex-col gap-3" role="radiogroup" aria-label="Plan de pago">
                  {edicion.planes.map((p) => {
                    const texto = describirPlan(p);
                    const elegido = p.id === planId;
                    return (
                      <button
                        key={p.id}
                        type="button"
                        role="radio"
                        aria-checked={elegido}
                        onClick={() => setPlanId(p.id)}
                        className={`flex items-center gap-4 w-full min-h-[72px] px-4 py-4 rounded-xl text-left ${
                          elegido ? "bg-cochinilla-suave border-2 border-cochinilla" : "bg-white border border-arena-linea"
                        }`}
                      >
                        <span className={`w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 ${elegido ? "border-cochinilla" : "border-arena-linea"}`}>
                          {elegido && <span className="w-2.5 h-2.5 rounded-full bg-cochinilla" />}
                        </span>
                        <span className="flex-1 flex flex-col">
                          <span className="font-semibold">{p.nombre}</span>
                          <span className="text-sm text-tinta-suave">{texto.detalle}</span>
                        </span>
                        <span className="font-semibold whitespace-nowrap">{texto.precio}</span>
                      </button>
                    );
                  })}
                </div>
              </Paso>
            </div>

            <aside className="flex-[0_1_340px] min-w-[280px] rounded-xl border border-arena-borde bg-white p-6 flex flex-col gap-4 lg:sticky lg:top-6">
              <h2 className="font-display font-semibold text-xl m-0">Resumen</h2>
              <div className="flex flex-col text-sm">
                <strong>{edicion.curso.nombre}</strong>
                <span className="text-tinta-suave first-letter:uppercase">{rangoMeses(edicion.fecha_inicio, edicion.fecha_fin)} · {MODALIDAD_CORTA[edicion.curso.modalidad] ?? ""}</span>
              </div>
              <hr className="border-arena-borde m-0" />
              {plan && (
                <>
                  <div className="flex justify-between gap-4 text-sm"><span>Plan</span><strong className="text-right">{plan.nombre}</strong></div>
                  <div className="flex justify-between gap-4 text-sm"><span>Hoy pagás</span><strong className="text-right">{textoPlan.hoy}</strong></div>
                  <span className="text-xs text-tinta-suave">{textoPlan.nota}</span>
                </>
              )}
              <label className="flex gap-3 items-start text-sm py-2">
                <input type="checkbox" className={CLASES_CASILLA} checked={acepta} onChange={(e) => setAcepta(e.target.checked)} />
                <span>
                  Acepto los{" "}
                  <Link to="/terminos" target="_blank" rel="noopener">términos de la inscripción</Link> y la{" "}
                  <Link to="/privacidad" target="_blank" rel="noopener">política de privacidad</Link>.
                </span>
              </label>
              {errorGeneral === "inscripcion_existente" ? (
                <p className="m-0 text-sm text-cochinilla" role="alert">
                  Ya tenés una inscripción en esta cohorte. <Link to="/mis-inscripciones">Ver mis inscripciones</Link>
                </p>
              ) : (
                errorGeneral && <p className="m-0 text-sm text-cochinilla" role="alert">{errorGeneral}</p>
              )}
              <button type="submit" className={CLASES_BOTON_PRINCIPAL} disabled={enviando || !plan}>
                {enviando ? "Un momento…" : edicion.hay_lugar ? "Pagar con Mercado Pago" : "Anotarme en la lista de espera"}
              </button>
              <span className="text-xs text-tinta-suave">
                {edicion.hay_lugar
                  ? "Te reservamos el lugar mientras pagás. La inscripción se confirma cuando se acredita el pago."
                  : "El cupo está completo. Si se libera un lugar te escribimos con el link para pagar."}
              </span>
            </aside>
          </form>
        )}
      </div>
      <PiePagina />
    </div>
  );
}
