import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authApi } from "../api/auth";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    let activo = true;
    (async () => {
      try {
        await authApi.csrf();
        const { data } = await authApi.me();
        if (activo) setUsuario(data);
      } catch {
        if (activo) setUsuario(null);
      } finally {
        if (activo) setCargando(false);
      }
    })();
    return () => {
      activo = false;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const { data } = await authApi.login(email, password);
    setUsuario(data);
    return data;
  }, []);

  const loginConGoogle = useCallback(async (credential) => {
    const { data } = await authApi.loginConGoogle(credential);
    setUsuario(data);
    return data;
  }, []);

  const registro = useCallback(async (datos) => {
    const { data } = await authApi.registro(datos);
    setUsuario(data);
    return data;
  }, []);

  /** Vuelve a pedir los datos de la sesión (por ejemplo, tras confirmar el email). */
  const actualizar = useCallback(async () => {
    try {
      const { data } = await authApi.me();
      setUsuario(data);
    } catch {
      // Queda lo que ya había: no es motivo para cerrar la sesión en pantalla.
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Sesión ya vencida o cerrada en otra pestaña: igual se sale en esta.
    } finally {
      // Que Google no vuelva a entrar solo con la misma cuenta.
      window.google?.accounts?.id?.disableAutoSelect?.();
      setUsuario(null);
    }
  }, []);

  return (
    <AuthContext.Provider value={{ usuario, cargando, login, loginConGoogle, registro, actualizar, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const contexto = useContext(AuthContext);
  if (!contexto) throw new Error("useAuth tiene que usarse dentro de AuthProvider");
  return contexto;
}
