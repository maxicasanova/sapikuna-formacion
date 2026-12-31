import { Component } from "react";
import { CLASES_BOTON_PRINCIPAL } from "../styles/botones";

/** Si una pantalla falla al dibujarse, muestra un mensaje en vez de dejar todo en
 * blanco. Tiene que ser una clase: React no ofrece esto en componentes funcionales. */
export default class LimiteDeError extends Component {
  state = { fallo: false };

  static getDerivedStateFromError() {
    return { fallo: true };
  }

  componentDidCatch(error, info) {
    console.error("Error al mostrar la página", error, info?.componentStack);
  }

  render() {
    if (!this.state.fallo) return this.props.children;
    return (
      <main className="font-sans text-tinta bg-fondo min-h-screen flex flex-col items-center justify-center gap-4 p-8 text-center" role="alert">
        <h1 className="font-display font-bold text-3xl m-0">Algo salió mal</h1>
        <p className="text-tinta-media m-0">No pudimos mostrar esta página. Recargala; si sigue pasando, escribinos.</p>
        <button type="button" className={CLASES_BOTON_PRINCIPAL} onClick={() => window.location.reload()}>Recargar</button>
        {/* <a> y no <Link>: recarga la aplicación entera. */}
        <a href="/">Ir al inicio</a>
      </main>
    );
  }
}
