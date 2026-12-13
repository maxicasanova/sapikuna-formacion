import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import Ingresar from "../pages/Ingresar";

vi.mock("../api/auth", () => ({ authApi: { googleConfig: vi.fn() } }));
const auth = vi.hoisted(() => ({ loginConGoogle: vi.fn() }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ usuario: null, cargando: false, login: vi.fn(), loginConGoogle: auth.loginConGoogle, logout: vi.fn() }),
}));

import { authApi } from "../api/auth";

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/ingresar?siguiente=/mis-talleres"]}>
      <Routes>
        <Route path="/ingresar" element={<Ingresar />} />
        <Route path="/mis-talleres" element={<p>mis talleres</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Ingresar con Google", () => {
  let google;

  beforeEach(() => {
    vi.clearAllMocks();
    google = { initialize: vi.fn(), renderButton: vi.fn(), disableAutoSelect: vi.fn() };
    window.google = { accounts: { id: google } };
  });

  afterEach(() => {
    delete window.google;
  });

  it("test_should_not_show_the_button_when_google_is_not_configured", async () => {
    authApi.googleConfig.mockResolvedValue({ data: { habilitado: false, client_id: null } });
    renderizar();
    await waitFor(() => expect(authApi.googleConfig).toHaveBeenCalled());
    expect(screen.queryByTestId("boton-google")).not.toBeInTheDocument();
    expect(google.initialize).not.toHaveBeenCalled();
  });

  it("test_should_render_the_button_with_our_client_id_and_log_in_with_the_credential", async () => {
    authApi.googleConfig.mockResolvedValue({ data: { habilitado: true, client_id: "123.apps.googleusercontent.com" } });
    auth.loginConGoogle.mockResolvedValue({ id: 1 });
    renderizar();

    await waitFor(() => expect(google.renderButton).toHaveBeenCalled());
    const opciones = google.initialize.mock.calls[0][0];
    expect(opciones).toMatchObject({ client_id: "123.apps.googleusercontent.com", auto_select: false });

    await opciones.callback({ credential: "id-token" });

    expect(auth.loginConGoogle).toHaveBeenCalledWith("id-token");
    expect(await screen.findByText("mis talleres")).toBeInTheDocument();
  });

  it("test_should_show_the_backend_message_when_google_login_is_rejected", async () => {
    authApi.googleConfig.mockResolvedValue({ data: { habilitado: true, client_id: "123.apps.googleusercontent.com" } });
    auth.loginConGoogle.mockRejectedValue({
      response: { status: 409, data: { code: "google_usar_contrasena", detail: "Ya tenés una cuenta con ese email. Entrá con tu contraseña." } },
    });
    renderizar();

    await waitFor(() => expect(google.initialize).toHaveBeenCalled());
    await google.initialize.mock.calls[0][0].callback({ credential: "id-token" });

    expect(await screen.findByText("Ya tenés una cuenta con ese email. Entrá con tu contraseña.")).toBeInTheDocument();
  });
});
