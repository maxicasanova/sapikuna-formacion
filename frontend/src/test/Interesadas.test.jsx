import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import Interesadas from "../pages/Interesadas";
import { usuario } from "./datos";

vi.mock("../api/interesadas", () => ({ interesadasApi: { listar: vi.fn(), estadoAviso: vi.fn(), exportar: vi.fn(), avisar: vi.fn(), borrar: vi.fn() } }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { interesadasApi } from "../api/interesadas";

const LISTA = [
  { id: 1, nombre: "Ana Pérez", email: "ana@example.com", created_at: "2027-02-01T15:00:00Z", avisada_en: null },
  { id: 2, nombre: "Bea", email: "bea@example.com", created_at: "2027-02-02T15:00:00Z", avisada_en: null },
  { id: 3, nombre: "Caro", email: "caro@example.com", created_at: "2026-10-02T15:00:00Z", avisada_en: "2026-11-01T12:00:00Z" },
];

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/panel/interesadas"]}>
      <Routes>
        <Route path="/panel/interesadas" element={<RutaConPermiso permiso="puede_ver_inscripciones"><Interesadas /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Interesadas", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    interesadasApi.listar.mockResolvedValue({ data: LISTA });
    interesadasApi.estadoAviso.mockResolvedValue({ data: { puede_avisar: true, motivo: "" } });
  });

  it("test_should_not_exist_without_permission_to_see_enrollments", () => {
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_only_list_when_the_user_can_just_see", async () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(await screen.findByText("Ana Pérez")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Avisar a las/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Descargar planilla" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Dar de baja/ })).not.toBeInTheDocument();
  });

  it("test_should_notify_pending_people_after_confirming", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    interesadasApi.avisar.mockResolvedValue({ data: { avisadas: 2 } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Avisar a las 2 pendientes" }));
    expect(interesadasApi.avisar).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Sí, avisar" }));

    expect(interesadasApi.avisar).toHaveBeenCalledTimes(1);
    expect(await screen.findByText("Listo: les escribimos a 2 personas.")).toBeInTheDocument();
  });

  it("test_should_notify_only_the_chosen_residency_list", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    interesadasApi.listar.mockResolvedValue({
      data: [...LISTA, { id: 4, nombre: "Dora", email: "dora@example.com", residencia: 5, residencia_nombre: "Residencia en Tafí", created_at: "2027-02-02T15:00:00Z", avisada_en: null }],
    });
    interesadasApi.avisar.mockResolvedValue({ data: { avisadas: 1 } });
    renderizar();

    expect(await screen.findByRole("button", { name: "Avisar a las 2 pendientes" })).toBeInTheDocument();
    expect(screen.queryByText("Dora")).not.toBeInTheDocument();
    await user.selectOptions(screen.getByLabelText("Lista"), "Residencia en Tafí");
    expect(screen.getByText("Dora")).toBeInTheDocument();
    expect(screen.queryByText("Ana Pérez")).not.toBeInTheDocument();
    expect(interesadasApi.estadoAviso).toHaveBeenLastCalledWith(5);

    await user.click(await screen.findByRole("button", { name: "Avisar a la pendiente" }));
    await user.click(screen.getByRole("button", { name: "Sí, avisar" }));
    expect(interesadasApi.avisar).toHaveBeenCalledWith(5);
  });

  it("test_should_go_back_to_the_main_list_when_the_last_person_of_a_residency_is_removed", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    const dora = { id: 4, nombre: "Dora", email: "dora@example.com", residencia: 5, residencia_nombre: "Residencia en Tafí", created_at: "2027-02-02T15:00:00Z", avisada_en: null };
    interesadasApi.listar.mockResolvedValueOnce({ data: [...LISTA, dora] });
    interesadasApi.borrar.mockResolvedValue({});
    renderizar();

    await user.selectOptions(await screen.findByLabelText("Lista"), "Residencia en Tafí");
    await user.click(screen.getByRole("button", { name: "Dar de baja a Dora" }));

    expect(await screen.findByText("Ana Pérez")).toBeInTheDocument();
    expect(interesadasApi.estadoAviso).toHaveBeenLastCalledWith(null);
    expect(await screen.findByRole("button", { name: "Avisar a las 2 pendientes" })).toBeInTheDocument();
  });

  it("test_should_show_why_it_could_not_notify", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    interesadasApi.avisar.mockRejectedValue({
      response: { status: 409, data: { code: "inscripcion_cerrada", detail: "Para avisar, la cohorte de la página principal tiene que tener la inscripción abierta." } },
    });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Avisar a las 2 pendientes" }));
    await user.click(screen.getByRole("button", { name: "Sí, avisar" }));
    expect(await screen.findByText(/tiene que tener la inscripción abierta/)).toBeInTheDocument();
  });

  it("test_should_explain_instead_of_offering_to_notify_when_enrollment_is_closed", async () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    interesadasApi.estadoAviso.mockResolvedValue({
      data: { puede_avisar: false, motivo: "Para avisar, la cohorte de la página principal tiene que tener la inscripción abierta." },
    });
    renderizar();

    expect(await screen.findByText(/cuando esté abierta vas a poder avisarles/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Avisar a/ })).not.toBeInTheDocument();
  });

  it("test_should_use_singular_when_only_one_person_is_pending", async () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    interesadasApi.listar.mockResolvedValue({ data: [LISTA[0], LISTA[2]] });
    renderizar();

    expect(await screen.findByRole("button", { name: "Avisar a la pendiente" })).toBeInTheDocument();
  });
});
