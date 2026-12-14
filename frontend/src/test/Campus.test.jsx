import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import Campus from "../pages/Campus";
import { usuario } from "./datos";

vi.mock("../api/campus", () => ({
  campusEscuelaApi: {
    ediciones: vi.fn(), modulos: vi.fn(), crearModulo: vi.fn(), actualizarModulo: vi.fn(), borrarModulo: vi.fn(),
    materiales: vi.fn(), crearMaterial: vi.fn(), actualizarMaterial: vi.fn(), borrarMaterial: vi.fn(),
    clases: vi.fn(), crearClase: vi.fn(), actualizarClase: vi.fn(),
  },
}));
vi.mock("../api/archivos", () => ({ archivosApi: { subirMaterial: vi.fn() }, LIMITE_MATERIAL: 30 * 1024 * 1024 }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { archivosApi } from "../api/archivos";
import { campusEscuelaApi } from "../api/campus";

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
    campusEscuelaApi.ediciones.mockResolvedValue({
      data: [
        { id: 9, nombre: "Cohorte 2026", curso: "Diplomatura", fecha_inicio: "2026-03-01", fecha_fin: "2026-03-31" },
        { id: 7, nombre: "Cohorte abril 2027", curso: "Diplomatura", fecha_inicio: "2027-04-05", fecha_fin: "2099-12-01" },
      ],
    });
    campusEscuelaApi.clases.mockResolvedValue({ data: [CLASE] });
    campusEscuelaApi.modulos.mockResolvedValue({ data: [MODULO] });
    campusEscuelaApi.materiales.mockResolvedValue({ data: [] });
  });

  it("test_should_not_exist_without_the_campus_permission", () => {
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_start_on_the_current_cohort_and_show_times_in_argentina", async () => {
    renderizar();
    expect(await screen.findByLabelText("Cohorte")).toHaveValue("7");
    await waitFor(() => expect(campusEscuelaApi.clases).toHaveBeenCalledWith(7));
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
    fireEvent.change(inicio, { target: { value: "2027-04-17T18:00" } });
    expect(within(form).getByRole("checkbox")).toBeChecked();
    await user.click(within(form).getByRole("button", { name: "Guardar cambios" }));

    const [id, cuerpo, avisar] = campusEscuelaApi.actualizarClase.mock.calls[0];
    expect(id).toBe(5);
    expect(cuerpo.inicio).toBe("2027-04-17T18:00:00-03:00");
    expect(avisar).toBe(true);
    expect(await within(screen.getByTestId("form-clase")).findByText("Guardado. Avisamos a 12 inscriptas.")).toBeInTheDocument();
  });

  it("test_should_save_the_weekly_detail_of_a_module_one_item_per_line", async () => {
    const user = userEvent.setup();
    campusEscuelaApi.actualizarModulo.mockResolvedValue({ data: MODULO });
    renderizar();

    const modulo = await screen.findByTestId("modulo-3");
    await user.click(within(modulo).getByText(/Detalle semanal/));
    await user.click(within(modulo).getByRole("button", { name: "Agregar semana" }));
    await user.type(within(modulo).getByLabelText("Título de la semana 1"), "Semana 1 · 6 hs");
    await user.type(within(modulo).getByLabelText("Contenidos de la semana 1"), "Cát. A: urdimbre{enter}Cát. B: vocabulario");
    await user.click(within(modulo).getByRole("button", { name: "Guardar detalle" }));

    expect(campusEscuelaApi.actualizarModulo).toHaveBeenCalledWith(3, {
      semanas: [{ titulo: "Semana 1 · 6 hs", contenidos: ["Cát. A: urdimbre", "Cát. B: vocabulario"] }],
    });
  });

  it("test_should_show_the_weekly_detail_already_loaded_and_let_remove_a_week", async () => {
    const user = userEvent.setup();
    campusEscuelaApi.modulos.mockResolvedValue({
      data: [{ ...MODULO, semanas: [{ titulo: "Semana 1", contenidos: ["a"] }, { titulo: "Semana 2", contenidos: ["b", "c"] }] }],
    });
    campusEscuelaApi.actualizarModulo.mockResolvedValue({ data: MODULO });
    renderizar();

    const modulo = await screen.findByTestId("modulo-3");
    await user.click(within(modulo).getByText(/Detalle semanal \(2 semanas\)/));
    expect(within(modulo).getByLabelText("Contenidos de la semana 2")).toHaveValue("b\nc");
    await user.click(within(modulo).getByRole("button", { name: "Quitar semana 1" }));
    await user.click(within(modulo).getByRole("button", { name: "Guardar detalle" }));

    expect(campusEscuelaApi.actualizarModulo).toHaveBeenCalledWith(3, { semanas: [{ titulo: "Semana 2", contenidos: ["b", "c"] }] });
  });

  it("test_should_add_material_as_a_link_to_a_module", async () => {
    const user = userEvent.setup();
    campusEscuelaApi.crearMaterial.mockResolvedValue({ data: { id: 1 } });
    renderizar();

    const modulo = await screen.findByTestId("modulo-3");
    await user.click(within(modulo).getByLabelText("Pegar un link"));
    await user.type(within(modulo).getByLabelText("Título del material"), "Lectura 1");
    await user.type(within(modulo).getByLabelText("Link (Google Drive u otro)"), "https://drive.google.com/l1");
    await user.click(within(modulo).getByRole("button", { name: "Agregar" }));

    expect(campusEscuelaApi.crearMaterial).toHaveBeenCalledWith({ titulo: "Lectura 1", url: "https://drive.google.com/l1", tipo: "lectura", modulo: 3 });
  });

  it("test_should_upload_a_file_and_create_the_material_with_it", async () => {
    const user = userEvent.setup();
    archivosApi.subirMaterial.mockResolvedValue({ data: { id: "abc-123", nombre: "urdido.pdf" } });
    campusEscuelaApi.crearMaterial.mockResolvedValue({ data: { id: 2 } });
    renderizar();

    const modulo = await screen.findByTestId("modulo-3");
    await user.type(within(modulo).getByLabelText("Título del material"), "Apunte de urdido");
    const pdf = new File(["%PDF-1.4"], "urdido.pdf", { type: "application/pdf" });
    await user.upload(within(modulo).getByLabelText("Archivo (PDF, JPG o PNG, hasta 30 MB)"), pdf);
    await user.click(within(modulo).getByRole("button", { name: "Agregar" }));

    await waitFor(() => expect(archivosApi.subirMaterial).toHaveBeenCalledWith(pdf));
    await waitFor(() => expect(campusEscuelaApi.crearMaterial).toHaveBeenCalled());
    expect(campusEscuelaApi.crearMaterial).toHaveBeenCalledWith({ titulo: "Apunte de urdido", tipo: "lectura", archivo: "abc-123", modulo: 3 });
  });
});
