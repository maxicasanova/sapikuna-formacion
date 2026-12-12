import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import Panel from "../pages/Panel";
import { EDICION, usuario } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { edicion: vi.fn(), portada: vi.fn() } }));
vi.mock("../api/panel", () => ({
  panelApi: { listar: vi.fn(), resumen: vi.fn(), detalle: vi.fn(), exportar: vi.fn(), ofrecerLugar: vi.fn(), cancelar: vi.fn() },
}));
const auth = vi.hoisted(() => ({ usuario: null, cargando: false, logout: vi.fn() }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth }));

import { panelApi } from "../api/panel";
import { publicoApi } from "../api/publico";

const FILA = {
  id: 9,
  estado: "lista_espera",
  estado_display: "Lista de espera",
  alumna: { id: 3, nombre: "Rosario", apellido: "Ibarra", email: "rosario@ejemplo.com" },
  edicion: { id: 7, nombre: "Cohorte abril 2027", curso: "Diplomatura" },
  plan: { id: 1, nombre: "Pago único", moneda: "ARS" },
  documento: "27999888",
  telefono: "+54 9 381",
  pais: "Argentina",
  provincia_ciudad: "Tafí",
  experiencia_previa_display: "No, empiezo de cero",
  como_nos_conocio_display: "Instagram",
  reserva_vence_en: null,
  confirmada_en: null,
  cancelada_en: null,
  cancelada_por: null,
  created_at: "2027-01-10T14:00:00Z",
  pagado: "0.00",
  pagos: [],
};
const RESUMEN = { cupo: 20, lugares_ocupados: 12, hay_lugar: true, confirmadas: 10, pendientes: 2, lista_espera: 1, vencidas: 0, canceladas: 0, recaudado: [{ moneda: "ARS", total: "6700000.00" }] };

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/panel"]}>
      <Routes>
        <Route path="/panel" element={<RutaConPermiso permiso="puede_ver_inscripciones"><Panel /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Panel de la escuela", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    publicoApi.portada.mockResolvedValue({ data: { edicion_destacada: EDICION.slug, pagina: {} } });
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    panelApi.listar.mockResolvedValue({ data: { count: 1, next: null, previous: null, results: [FILA] } });
    panelApi.resumen.mockResolvedValue({ data: RESUMEN });
    panelApi.detalle.mockResolvedValue({ data: FILA });
  });

  it("test_should_not_exist_for_a_user_without_permission", () => {
    auth.usuario = usuario();
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_show_summary_and_rows_and_hide_export_without_permission", async () => {
    auth.usuario = usuario({ puede_ver_inscripciones: true });
    renderizar();

    expect(await screen.findByText("Rosario Ibarra")).toBeInTheDocument();
    expect(screen.getByText("12 / 20")).toBeInTheDocument();
    expect(panelApi.listar).toHaveBeenCalledWith({ edicion: 7, page: 1 });
    expect(screen.queryByRole("button", { name: "Exportar a planilla" })).not.toBeInTheDocument();
  });

  it("test_should_filter_by_state_when_clicking_a_tab", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario({ puede_ver_inscripciones: true });
    renderizar();
    await screen.findByText("Rosario Ibarra");

    await user.click(screen.getByRole("button", { name: "Lista de espera" }));

    expect(panelApi.listar).toHaveBeenLastCalledWith({ edicion: 7, page: 1, estado: "lista_espera" });
  });

  it("test_should_hide_actions_in_the_record_without_manage_permission", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario({ puede_ver_inscripciones: true });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Ver ficha" }));

    const ficha = await screen.findByTestId("ficha-inscripcion");
    expect(within(ficha).getByText("27999888")).toBeInTheDocument();
    expect(within(ficha).queryByRole("button", { name: "Ofrecer lugar" })).not.toBeInTheDocument();
    expect(within(ficha).queryByRole("button", { name: "Cancelar inscripción" })).not.toBeInTheDocument();
  });

  it("test_should_offer_a_place_from_the_record_with_manage_permission", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true, puede_exportar_inscripciones: true });
    panelApi.ofrecerLugar.mockResolvedValue({ data: { ...FILA, estado: "pendiente_pago", estado_display: "Pago pendiente" } });
    renderizar();

    expect(await screen.findByRole("button", { name: "Exportar a planilla" })).toBeInTheDocument();
    await user.click(await screen.findByRole("button", { name: "Ver ficha" }));
    await user.click(await screen.findByRole("button", { name: "Ofrecer lugar" }));

    expect(panelApi.ofrecerLugar).toHaveBeenCalledWith(9);
    expect(await within(screen.getByTestId("ficha-inscripcion")).findByText("Pago pendiente")).toBeInTheDocument();
  });

  it("test_should_ask_for_confirmation_before_cancelling", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true });
    panelApi.cancelar.mockResolvedValue({ data: { ...FILA, estado: "cancelada", estado_display: "Cancelada" } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Ver ficha" }));
    await user.click(await screen.findByRole("button", { name: "Cancelar inscripción" }));
    expect(panelApi.cancelar).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Sí, cancelar" }));

    expect(panelApi.cancelar).toHaveBeenCalledWith(9);
  });
});


describe("Panel: respuestas fuera de orden", () => {
  it("test_should_ignore_a_stale_response_when_filters_change_quickly", async () => {
    const user = userEvent.setup();
    auth.usuario = usuario({ puede_ver_inscripciones: true });
    publicoApi.portada.mockResolvedValue({ data: { edicion_destacada: EDICION.slug, pagina: {} } });
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    panelApi.resumen.mockResolvedValue({ data: RESUMEN });
    let resolverLento;
    const OTRA = { ...FILA, id: 10, alumna: { ...FILA.alumna, nombre: "Lenta", apellido: "Vieja" } };
    panelApi.listar.mockImplementation((params) => {
      if (params.estado === "lista_espera") {
        return new Promise((r) => { resolverLento = () => r({ data: { count: 1, next: null, previous: null, results: [OTRA] } }); });
      }
      return Promise.resolve({ data: { count: 1, next: null, previous: null, results: [FILA] } });
    });
    renderizar();
    await screen.findByText("Rosario Ibarra");

    await user.click(screen.getByRole("button", { name: "Lista de espera" }));
    await user.click(screen.getByRole("button", { name: "Todas" }));
    await screen.findByText("Rosario Ibarra");
    resolverLento();
    await new Promise((r) => setTimeout(r, 0));

    expect(screen.queryByText("Lenta Vieja")).not.toBeInTheDocument();
    expect(screen.getByText("Rosario Ibarra")).toBeInTheDocument();
  });
});
