import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import Campus from "../pages/Campus";
import { usuario } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { edicion: vi.fn() } }));
vi.mock("../api/campus", () => ({
  campusEscuelaApi: {
    modulos: vi.fn(), crearModulo: vi.fn(), actualizarModulo: vi.fn(), borrarModulo: vi.fn(),
    materiales: vi.fn(), crearMaterial: vi.fn(), actualizarMaterial: vi.fn(), borrarMaterial: vi.fn(),
    clases: vi.fn(), crearClase: vi.fn(), actualizarClase: vi.fn(),
  },
}));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { campusEscuelaApi } from "../api/campus";
import { publicoApi } from "../api/publico";

const CLASE = {
  id: 5, edicion: 7, modulo: null, tipo: "virtual", titulo: "Urdido", descripcion: "", inicio: "2027-04-10T21:00:00Z",
  duracion_minutos: 120, lugar: "", link_reunion: "https://meet.google.com/a", link_grabacion: "", cancelada: false,
};
const MODULO = { id: 3, edicion: 7, titulo: "Cátedra A", descripcion: "", orden: 1, disponible_desde: null };

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/panel/campus"]}>
      <Routes>
        <Route path="/panel/campus" element={<RutaConPermiso permiso="puede_gestionar_campus"><Campus /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Campus (panel)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: usuario({ puede_gestionar_campus: true }), cargando: false, logout: vi.fn() };
    publicoApi.edicion.mockResolvedValue({ data: { id: 7, nombre: "Cohorte abril 2027", curso: { nombre: "Diplomatura" } } });
    campusEscuelaApi.clases.mockResolvedValue({ data: [CLASE] });
    campusEscuelaApi.modulos.mockResolvedValue({ data: [MODULO] });
    campusEscuelaApi.materiales.mockResolvedValue({ data: [] });
  });

  it("test_should_not_exist_without_the_campus_permission", () => {
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_show_class_times_in_argentina", async () => {
    renderizar();
    expect(await screen.findByText(/sábado 10\/04 · 18:00/)).toBeInTheDocument();
  });

  it("test_should_move_a_class_and_report_how_many_students_were_notified", async () => {
    const user = userEvent.setup();
    campusEscuelaApi.actualizarClase.mockResolvedValue({ data: { ...CLASE, inicio: "2027-04-17T21:00:00Z", avisos_enviados: 12 } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Editar" }));
    const form = screen.getByTestId("form-clase");
    const inicio = within(form).getByLabelText("Día y hora (hora de Argentina)");
    expect(inicio).toHaveValue("2027-04-10T18:00");
    await user.clear(inicio);
    await user.type(inicio, "2027-04-17T18:00");
    expect(within(form).getByRole("checkbox")).toBeChecked();
    await user.click(within(form).getByRole("button", { name: "Guardar cambios" }));

    const [id, cuerpo, avisar] = campusEscuelaApi.actualizarClase.mock.calls[0];
    expect(id).toBe(5);
    expect(cuerpo.inicio).toBe("2027-04-17T18:00:00-03:00");
    expect(avisar).toBe(true);
    expect(await within(screen.getByTestId("form-clase")).findByText("Avisamos a 12 inscriptas.")).toBeInTheDocument();
  });

  it("test_should_add_material_as_a_link_to_a_module", async () => {
    const user = userEvent.setup();
    campusEscuelaApi.crearMaterial.mockResolvedValue({ data: { id: 1 } });
    renderizar();

    const modulo = await screen.findByTestId("modulo-3");
    await user.type(within(modulo).getByLabelText("Título del material"), "Lectura 1");
    await user.type(within(modulo).getByLabelText("Link (Google Drive u otro)"), "https://drive.google.com/l1");
    await user.click(within(modulo).getByRole("button", { name: "Agregar" }));

    expect(campusEscuelaApi.crearMaterial).toHaveBeenCalledWith({ titulo: "Lectura 1", url: "https://drive.google.com/l1", tipo: "lectura", modulo: 3 });
  });
});
