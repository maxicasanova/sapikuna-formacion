import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

/** Recuerda confirmar el email: sin eso, la contraseña puede dejar de servir. */
export default function AvisoConfirmarEmail() {
  const { usuario } = useAuth();
  if (usuario?.email_confirmado !== false) return null;
  return (
    <p className="rounded-lg bg-arena px-4 py-3 text-sm mb-6">
      Todavía no confirmaste tu email. Buscá el correo que te mandamos o <Link to="/confirmar-email">pedí un link nuevo</Link>.
    </p>
  );
}
