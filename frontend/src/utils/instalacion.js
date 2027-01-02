/** Chrome avisa una sola vez, apenas carga la página, que el sitio se puede
 * instalar: se guarda ese aviso para usarlo cuando la persona toque "Instalar
 * la app". En Safari y Firefox el aviso no existe y el botón no aparece. */
let aviso = null;
const suscriptos = new Set();

function cambiar(nuevo) {
  aviso = nuevo;
  suscriptos.forEach((avisar) => avisar());
}

window.addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault(); // sin el cartel automático de Chrome sobre la portada
  cambiar(e);
});
window.addEventListener("appinstalled", () => cambiar(null));

export const sePuedeInstalar = () => aviso !== null;

export function suscribir(avisar) {
  suscriptos.add(avisar);
  return () => suscriptos.delete(avisar);
}

export async function instalar() {
  if (!aviso) return;
  const actual = aviso;
  cambiar(null); // cada aviso sirve una sola vez; si cancela, Chrome puede mandar otro
  try {
    await actual.prompt();
  } catch {
    // Chrome no lo aceptó (por ejemplo, ya se estaba instalando): queda el menú del navegador.
  }
}
