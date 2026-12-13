import { cloneElement, isValidElement, useId } from "react";

export default function Campo({ etiqueta, error, ayuda, children }) {
  const id = useId();
  const nota = error || ayuda;
  // La ayuda y el error van fuera del <label> para que no formen parte del
  // nombre del campo; el lector de pantalla los lee como descripción.
  const control = nota && isValidElement(children) ? cloneElement(children, { "aria-describedby": id }) : children;
  return (
    <div className="flex flex-col gap-1.5">
      <label className="flex flex-col gap-1.5 text-sm font-medium">
        {etiqueta}
        {control}
      </label>
      {nota && (
        <span id={id} className={`text-xs ${error ? "text-cochinilla" : "text-tinta-suave"}`}>
          {nota}
        </span>
      )}
    </div>
  );
}

export const CLASES_INPUT =
  "w-full min-h-[44px] px-3 py-2.5 border border-arena-linea rounded-lg bg-white text-tinta font-normal focus:outline-none focus:ring-2 focus:ring-cochinilla/40";

/** Las reglas de AUTH_PASSWORD_VALIDATORS (backend/config/settings/base.py),
 * dichas antes de que la persona elija la contraseña. */
export const REGLAS_CONTRASENA =
  "Al menos 8 caracteres. No puede ser solo números, ni una contraseña muy usada, ni parecida a tu nombre o email.";
