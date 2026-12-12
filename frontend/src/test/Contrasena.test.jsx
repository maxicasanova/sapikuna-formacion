import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import OlvideContrasena from "../pages/OlvideContrasena";
import RestablecerContrasena from "../pages/RestablecerContrasena";

vi.mock("../api/auth", () => ({ authApi: { olvideContrasena: vi.fn(), restablecerContrasena: vi.fn() } }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ usuario: null, logout: vi.fn() }) }));

import { authApi } from "../api/auth";

describe("Recuperar contraseña", () => {
  beforeEach(() => vi.clearAllMocks());

  it("test_should_show_the_generic_message_after_asking_for_the_link", async () => {
    const user = userEvent.setup();
    authApi.olvideContrasena.mockResolvedValue({ data: { detail: "Si hay una cuenta con ese email, te mandamos un link." } });
    render(<MemoryRouter><OlvideContrasena /></MemoryRouter>);

    await user.type(screen.getByLabelText("Email"), "rosa@ejemplo.com");
    await user.click(screen.getByRole("button", { name: "Mandame el link" }));

    expect(authApi.olvideContrasena).toHaveBeenCalledWith("rosa@ejemplo.com");
    expect(await screen.findByRole("status")).toHaveTextContent("Si hay una cuenta");
  });

  it("test_should_send_uid_token_and_new_password_from_the_link", async () => {
    const user = userEvent.setup();
    authApi.restablecerContrasena.mockResolvedValue({ data: {} });
    render(
      <MemoryRouter initialEntries={["/restablecer-contrasena?uid=Mw&token=abc-123"]}>
        <RestablecerContrasena />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText("Contraseña nueva"), "telar-nuevo-2027");
    await user.type(screen.getByLabelText("Repetila"), "telar-nuevo-2027");
    await user.click(screen.getByRole("button", { name: "Guardar contraseña" }));

    expect(authApi.restablecerContrasena).toHaveBeenCalledWith({ uid: "Mw", token: "abc-123", password: "telar-nuevo-2027" });
    expect(await screen.findByRole("status")).toHaveTextContent("ya cambiaste tu contraseña");
  });

  it("test_should_not_send_when_passwords_do_not_match", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/restablecer-contrasena?uid=Mw&token=abc"]}>
        <RestablecerContrasena />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText("Contraseña nueva"), "una-clave-larga");
    await user.type(screen.getByLabelText("Repetila"), "otra-clave-larga");
    await user.click(screen.getByRole("button", { name: "Guardar contraseña" }));

    expect(screen.getByText("Las dos contraseñas no coinciden.")).toBeInTheDocument();
    expect(authApi.restablecerContrasena).not.toHaveBeenCalled();
  });

  it("test_should_offer_a_new_link_when_the_token_expired", async () => {
    const user = userEvent.setup();
    authApi.restablecerContrasena.mockRejectedValue({ response: { data: { code: "link_invalido", detail: "El link venció" } } });
    render(
      <MemoryRouter initialEntries={["/restablecer-contrasena?uid=Mw&token=viejo"]}>
        <RestablecerContrasena />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText("Contraseña nueva"), "telar-nuevo-2027");
    await user.type(screen.getByLabelText("Repetila"), "telar-nuevo-2027");
    await user.click(screen.getByRole("button", { name: "Guardar contraseña" }));

    expect(await screen.findByRole("link", { name: "Pedí uno nuevo" })).toHaveAttribute("href", "/olvide-contrasena");
  });
});
