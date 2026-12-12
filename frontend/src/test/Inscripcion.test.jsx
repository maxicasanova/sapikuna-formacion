import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import Inscripcion from "../pages/Inscripcion";
import { EDICION, inscripcion, usuario } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { edicion: vi.fn() } }));
vi.mock("../utils/navegacion", () => ({ navegarAfuera: vi.fn() }));
vi.mock("../api/inscripciones", () => ({ inscripcionesApi: { crear: vi.fn() } }));
const auth = vi.hoisted(() => ({ usuario: null, cargando: false, login: vi.fn(), registro: vi.fn(), logout: vi.fn() }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth }));

import { inscripcionesApi } from "../api/inscripciones";
import { navegarAfuera } from "../utils/navegacion";
import { publicoApi } from "../api/publico";

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/inscripcion/diplomatura-2027"]}>
      <Routes>
        <Route path="/inscripcion/:slug" element={<Inscripcion />} />
        <Route path="/inscripciones/:id/resultado" element={<p>pantalla de resultado</p>} />
      </Routes>
    </MemoryRouter>
  );
}

async function completarDatos(user) {
  await user.type(await screen.findByLabelText("DNI o pasaporte"), "30111222");
  await user.type(screen.getByLabelText("Teléfono (WhatsApp)"), "+54 9 381 555");
}

describe("Inscripción", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.usuario = null;
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
  });

  it("test_should_create_account_then_enroll_sending_only_ids_and_go_to_mercadopago", async () => {
    const user = userEvent.setup();
    auth.registro.mockImplementation(async () => {
      auth.usuario = usuario();
    });
    inscripcionesApi.crear.mockResolvedValue({ data: inscripcion({ checkout_url: "https://mp.test/pref-1" }) });
    renderizar();

    await user.type(await screen.findByLabelText("Nombre"), "Rosa");
    await user.type(screen.getByLabelText("Apellido"), "Paz");
    await user.type(screen.getByLabelText("Email"), "rosa@ejemplo.com");
    await user.type(screen.getByLabelText("Contraseña"), "clave-segura-123");
    await completarDatos(user);
    await user.click(screen.getByRole("radio", { name: /Matrícula \+ cuotas/ }));
    expect(screen.getByText("ARS 90.000 (matrícula)")).toBeInTheDocument();
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Pagar con Mercado Pago" }));

    expect(auth.registro).toHaveBeenCalledWith({ first_name: "Rosa", last_name: "Paz", email: "rosa@ejemplo.com", password: "clave-segura-123" });
    const enviado = inscripcionesApi.crear.mock.calls[0][0];
    expect(enviado).toMatchObject({ edicion: 7, plan: 2, documento: "30111222", acepta_terminos: true });
    expect(Object.keys(enviado).some((k) => k.includes("monto"))).toBe(false);
    expect(navegarAfuera).toHaveBeenCalledWith("https://mp.test/pref-1");
  });

  it("test_should_require_accepting_the_terms", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario();
    renderizar();

    await completarDatos(user);
    await user.click(await screen.findByRole("button", { name: "Pagar con Mercado Pago" }));

    expect(screen.getByRole("alert")).toHaveTextContent("aceptar los términos");
    expect(inscripcionesApi.crear).not.toHaveBeenCalled();
  });

  it("test_should_go_to_result_page_when_enrollment_goes_to_waiting_list", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario();
    publicoApi.edicion.mockResolvedValue({ data: { ...EDICION, hay_lugar: false } });
    inscripcionesApi.crear.mockResolvedValue({ data: inscripcion({ estado: "lista_espera" }) });
    renderizar();

    await completarDatos(user);
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Anotarme en la lista de espera" }));

    expect(await screen.findByText("pantalla de resultado")).toBeInTheDocument();
  });

  it("test_should_link_to_my_enrollments_when_already_enrolled", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario();
    inscripcionesApi.crear.mockRejectedValue({ response: { data: { code: "inscripcion_existente", detail: "Ya tenés…" } } });
    renderizar();

    await completarDatos(user);
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Pagar con Mercado Pago" }));

    expect(await screen.findByRole("link", { name: "Ver mis inscripciones" })).toHaveAttribute("href", "/mis-inscripciones");
  });
});
