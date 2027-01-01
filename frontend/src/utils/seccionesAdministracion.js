/** Secciones del panel, cada una con el permiso que la muestra.
 * `salvo`: se oculta si también está ese permiso (se llega desde otra sección).
 * `tambien`: rutas donde la sección se marca como activa además de la propia. */
const SECCIONES = [
  { to: "/panel", texto: "Inscripciones", permiso: "puede_ver_inscripciones", end: true, tambien: ["/panel/interesadas"] },
  {
    to: "/panel/talleres/solicitudes",
    texto: "Pedidos de talleres",
    permiso: "puede_ver_inscripciones",
    tambien: ["/panel/talleres"],
  },
  // Con permiso de inscripciones, "Editar talleres" está dentro de Pedidos de talleres.
  {
    to: "/panel/talleres",
    texto: "Editar talleres",
    permiso: "puede_gestionar_talleres",
    salvo: "puede_ver_inscripciones",
    end: true,
  },
  { to: "/panel/campus", texto: "Clases y material", permiso: "puede_gestionar_campus" },
  { to: "/panel/actividades", texto: "Actividades", permiso: "puede_gestionar_campus" },
  { to: "/panel/pagina", texto: "Página principal", permiso: "puede_editar_pagina" },
  { to: "/panel/escuela", texto: "Página La escuela", permiso: "puede_editar_pagina" },
  { to: "/panel/residencias", texto: "Residencias", permiso: "puede_gestionar_oferta" },
  { to: "/panel/configuracion", texto: "Configuración", permiso: "puede_gestionar_oferta" },
];

export function seccionesVisibles(permisos) {
  const p = permisos ?? {};
  return SECCIONES.filter((s) => p[s.permiso] && !(s.salvo && p[s.salvo]));
}

export function seccionActiva(seccion, pathname) {
  const coincide = (ruta, exacta) => pathname === ruta || (!exacta && pathname.startsWith(`${ruta}/`));
  return coincide(seccion.to, seccion.end) || (seccion.tambien ?? []).some((r) => coincide(r, true));
}
