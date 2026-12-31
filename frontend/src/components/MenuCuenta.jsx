import { useEffect, useId, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { seccionesVisibles } from "../utils/seccionesAdministracion";
import Badge from "./Badge";

function nombreVisible(usuario) {
  const nombre = (usuario.first_name || "").trim();
  return nombre || usuario.email.split("@")[0];
}

function rol(usuario) {
  if (usuario.is_superuser) return { texto: "Superusuario", color: "purple" };
  if (usuario.is_staff || seccionesVisibles(usuario.permisos).length > 0) return { texto: "Equipo", color: "blue" };
  return null;
}

/** Botón con el nombre de quien está logueado; despliega sus accesos y "Salir". */
export default function MenuCuenta({ usuario, onSalir }) {
  const [abierto, setAbierto] = useState(false);
  const contenedor = useRef(null);
  const boton = useRef(null);
  const idPanel = useId();
  const { pathname } = useLocation();
  const etiqueta = rol(usuario);
  const nombre = nombreVisible(usuario);
  const cerrar = () => setAbierto(false);

  useEffect(() => setAbierto(false), [pathname]);

  useEffect(() => {
    if (!abierto) return undefined;
    const alClickAfuera = (e) => {
      if (contenedor.current && !contenedor.current.contains(e.target)) setAbierto(false);
    };
    const alEscape = (e) => {
      if (e.key === "Escape") {
        setAbierto(false);
        boton.current?.focus();
      }
    };
    document.addEventListener("mousedown", alClickAfuera);
    document.addEventListener("keydown", alEscape);
    return () => {
      document.removeEventListener("mousedown", alClickAfuera);
      document.removeEventListener("keydown", alEscape);
    };
  }, [abierto]);

  const alSalirElFoco = (e) => {
    if (!contenedor.current?.contains(e.relatedTarget)) setAbierto(false);
  };

  return (
    <div ref={contenedor} className="relative" onBlur={alSalirElFoco}>
      <button
        ref={boton}
        type="button"
        aria-label={`Cuenta de ${nombre}`}
        aria-expanded={abierto}
        aria-controls={idPanel}
        onClick={() => setAbierto((v) => !v)}
        className="flex min-h-11 items-center gap-2 rounded-full border border-arena-borde bg-arena px-3 py-1.5 text-tinta hover:border-arena-linea"
      >
        <span
          aria-hidden="true"
          className="flex h-6 w-6 items-center justify-center rounded-full bg-cochinilla text-xs font-semibold uppercase text-white"
        >
          {nombre.charAt(0)}
        </span>
        {/* En pantallas muy angostas queda la inicial: el nombre taparía la marca. */}
        <span className="hidden min-[380px]:inline-block max-w-[4rem] truncate sm:max-w-[10rem]">{nombre}</span>
        {etiqueta && (
          <span className="hidden sm:inline-flex">
            <Badge color={etiqueta.color} size="sm">
              {etiqueta.texto}
            </Badge>
          </span>
        )}
        <span aria-hidden="true" className="text-tinta-suave text-xs">
          ▾
        </span>
      </button>
      <div
        id={idPanel}
        hidden={!abierto}
        className="absolute right-0 z-20 mt-2 w-64 rounded-lg border border-arena-borde bg-white py-2 shadow-lg"
      >
        <div className="px-4 pb-2 mb-2 border-b border-arena-borde">
          <p className="m-0 text-xs text-tinta-suave">Sesión iniciada como</p>
          <p className="m-0 text-sm font-medium text-tinta break-all">{usuario.email}</p>
        </div>
        <Link to="/mis-talleres" onClick={cerrar} className="flex min-h-11 items-center px-4 text-tinta no-underline hover:bg-arena">
          Mis talleres
        </Link>
        <Link to="/mis-inscripciones" onClick={cerrar} className="flex min-h-11 items-center px-4 text-tinta no-underline hover:bg-arena">
          Mis inscripciones
        </Link>
        <button
          type="button"
          onClick={onSalir}
          className="flex min-h-11 w-full items-center px-4 text-left text-tinta-suave hover:bg-arena hover:text-tinta"
        >
          Salir
        </button>
      </div>
    </div>
  );
}
