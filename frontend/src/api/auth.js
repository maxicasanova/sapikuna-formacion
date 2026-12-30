import { client } from "./client";

export const authApi = {
  csrf: () => client.get("/auth/csrf/"),
  me: () => client.get("/auth/me/"),
  login: (email, password) => client.post("/auth/login/", { email, password }),
  registro: (datos) => client.post("/auth/registro/", datos),
  logout: () => client.post("/auth/logout/"),
  googleConfig: () => client.get("/auth/google/"),
  loginConGoogle: (credential) => client.post("/auth/google/login/", { credential }),
  olvideContrasena: (email) => client.post("/auth/contrasena/olvide/", { email }),
  confirmarEmail: (token) => client.post("/auth/email/confirmar/", { token }),
  reenviarConfirmacion: () => client.post("/auth/email/reenviar/"),
  restablecerContrasena: (datos) => client.post("/auth/contrasena/restablecer/", datos),
};
