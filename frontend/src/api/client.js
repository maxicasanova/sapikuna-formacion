import axios from "axios";

// Sesión por cookie HttpOnly + CSRF (nunca tokens en localStorage).
// axios lee la cookie `csrftoken` y la manda en `X-CSRFToken` en cada request
// del mismo origen; Django la valida en todo método no seguro.
export const client = axios.create({
  baseURL: "/api/v1",
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});
