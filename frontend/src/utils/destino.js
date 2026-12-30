/** Solo rutas internas: evita usar ?siguiente= para mandar a otro sitio. Los
 * navegadores toman "\" como "/" y saltean tabs y saltos de línea, así que
 * "/\otro.com" o "/<tab>/otro.com" también se rechazan. */
export function destinoSeguro(siguiente) {
  return siguiente && /^\/(?!\/)[^\\\s]*$/.test(siguiente) ? siguiente : "/mis-inscripciones";
}
