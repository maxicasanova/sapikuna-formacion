import { useId } from "react";
import { Link } from "react-router-dom";
import { useDesplegable } from "../hooks/useDesplegable";
import { useInstalacion } from "../hooks/useInstalacion";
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
  const { abierto, setAbierto, contenedor, boton, alSalirElFoco } = useDesplegable();
  const { instalable, instalar } = useInstalacion();
  const idPanel = useId();
  const etiqueta = rol(usuario);
  const nombre = nombreVisible(usuario);
  const cerrar = () => setAbierto(false);

  return (
    <div ref={contenedor} onBlur={alSalirElFoco}>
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
        {/* En el celular queda la inicial: con el nombre no entran la marca y la campana. */}
        <span className="hidden min-[460px]:inline-block max-w-[4rem] truncate sm:max-w-[10rem]">{nombre}</span>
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
        tabIndex={-1} // tocar adentro no cuenta como salir (Safari no enfoca los links)
        className="absolute right-0 sm:right-6 focus:outline-none z-20 mt-2 w-64 rounded-lg border border-arena-borde bg-white py-2 shadow-lg"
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
        {instalable && (
          <button
            type="button"
            onClick={() => {
              cerrar();
              instalar();
            }}
            className="flex min-h-11 w-full items-center px-4 text-left text-tinta hover:bg-arena"
          >
            Instalar la app
          </button>
        )}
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
