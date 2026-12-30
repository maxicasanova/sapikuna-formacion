import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import App from "../App";
import LimiteDeError from "../components/LimiteDeError";
import ConfirmarEmail from "../pages/ConfirmarEmail";
import CrearCuenta from "../pages/CrearCuenta";
import { usuario } from "./datos";

vi.mock("../api/auth", () => ({
  authApi: { googleConfig: vi.fn(() => Promise.resolve({ data: { habilitado: false } })), confirmarEmail: vi.fn(), reenviarConfirmacion: vi.fn() },
}));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { authApi } from "../api/auth";

function renderizar(ruta) {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <Routes>
        <Route path="/crear-cuenta" element={<CrearCuenta />} />
        <Route path="/confirmar-email" element={<ConfirmarEmail />} />
        <Route path="/mis-talleres" element={<p>mis talleres</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Cuenta", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: null, cargando: false, registro: vi.fn(), logout: vi.fn() };
  });

  async function completar(user) {
    await user.type(screen.getByLabelText("Nombre"), "Ana");
    await user.type(screen.getByLabelText("Apellido"), "Paz");
    await user.type(screen.getByLabelText("Email"), "ana@example.com");
    await user.type(screen.getByLabelText("Contraseña"), "clave-Larga-4821");
    await user.click(screen.getByRole("button", { name: "Crear cuenta" }));
  }

  it("test_should_create_the_account_and_go_to_the_requested_page", async () => {
    const user = userEvent.setup();
    auth.valor.registro.mockResolvedValue({ id: 1 });
    renderizar("/crear-cuenta?siguiente=/mis-talleres");
    await completar(user);
    expect(auth.valor.registro).toHaveBeenCalledWith({ first_name: "Ana", last_name: "Paz", email: "ana@example.com", password: "clave-Larga-4821" });
    expect(await screen.findByText("mis talleres")).toBeInTheDocument();
  });

  it("test_should_show_the_error_next_to_the_email_when_it_is_taken", async () => {
    const user = userEvent.setup();
    auth.valor.registro.mockRejectedValue({ response: { data: { code: "validacion", errors: { email: ["Ya existe una cuenta con este email."] } } } });
    renderizar("/crear-cuenta");
    await completar(user);
    expect(await screen.findByText("Ya existe una cuenta con este email.")).toBeInTheDocument();
  });

  it("test_should_ask_to_log_in_keeping_the_token_before_confirming_the_email", () => {
    renderizar("/confirmar-email#token=abc:1");
    const link = screen.getAllByRole("link", { name: "Iniciar sesión" }).find((l) => l.getAttribute("href").includes("confirmar"));
    expect(link).toHaveAttribute("href", `/ingresar?siguiente=${encodeURIComponent("/confirmar-email#token=abc:1")}`);
  });

  it("test_should_confirm_the_email_or_offer_a_new_link", async () => {
    const user = userEvent.setup();
    auth.valor.usuario = usuario();
    authApi.confirmarEmail.mockRejectedValue({ response: { data: { code: "link_invalido", detail: "El link venció o no es válido. Pedí uno nuevo." } } });
    authApi.reenviarConfirmacion.mockResolvedValue({ data: { detail: "Te mandamos un link nuevo. Revisá tu correo." } });
    renderizar("/confirmar-email#token=abc:1");

    await user.click(screen.getByRole("button", { name: "Confirmar mi email" }));
    expect(authApi.confirmarEmail).toHaveBeenCalledWith("abc:1");
    expect(await screen.findByRole("alert")).toHaveTextContent("El link venció");
    await user.click(screen.getByRole("button", { name: "Mandame un link nuevo" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Te mandamos un link nuevo");
  });

  it("test_should_show_a_not_found_page_for_an_unknown_address", () => {
    render(<MemoryRouter initialEntries={["/no-existe"]}><App /></MemoryRouter>);
    expect(screen.getByRole("heading", { name: "No encontramos esta página" })).toBeInTheDocument();
  });

  it("test_should_show_a_message_instead_of_a_blank_page_when_a_screen_crashes", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const Rota = () => { throw new Error("falla"); };
    render(<LimiteDeError><Rota /></LimiteDeError>);
    expect(screen.getByRole("heading", { name: "Algo salió mal" })).toBeInTheDocument();
    console.error.mockRestore();
  });
});
