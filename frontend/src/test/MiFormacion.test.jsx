import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import MiFormacion from "../pages/MiFormacion";
import { usuario } from "./datos";

vi.mock("../api/campus", () => ({ campusApi: { miFormacion: vi.fn() } }));
vi.mock("../api/actividades", () => ({ actividadesApi: { deCohorte: vi.fn(() => Promise.resolve({ data: [] })) } }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ usuario: usuario({}), cargando: false, logout: vi.fn() }) }));

import { campusApi } from "../api/campus";

const FUTURO = new Date(Date.now() + 7 * 86400000).toISOString();
const PASADO = new Date(Date.now() - 7 * 86400000).toISOString();

const DATOS = {
  edicion: { id: 7, nombre: "Cohorte abril 2027", curso: "Formación en Telar", link_whatsapp: "https://chat.whatsapp.com/grupo" },
  clases: [
    { id: 1, tipo: "virtual", tipo_display: "Clase virtual", titulo: "Urdido", inicio: PASADO, duracion_minutos: 120, lugar: "", link_reunion: "https://meet.google.com/a", link_grabacion: "https://drive.google.com/grabacion", cancelada: false, modulo: null },
    { id: 2, tipo: "virtual", tipo_display: "Clase virtual", titulo: "Tejido", inicio: FUTURO, duracion_minutos: 120, lugar: "", link_reunion: "https://meet.google.com/b", link_grabacion: "", cancelada: false, modulo: "Cátedra A" },
    { id: 3, tipo: "presencial", tipo_display: "Encuentro presencial", titulo: "Encuentro", inicio: FUTURO, duracion_minutos: 240, lugar: "Taller", link_reunion: "", link_grabacion: "", cancelada: true, modulo: null },
  ],
  modulos: [
    { id: 1, titulo: "Cátedra A", descripcion: "", disponible: true, disponible_desde: null, materiales: [
      { id: 1, titulo: "Lectura 1", descripcion: "", tipo: "lectura", tipo_display: "Lectura", url: "https://drive.google.com/l1", es_archivo: false, tamanio_bytes: null },
      { id: 4, titulo: "Apunte de urdido", descripcion: "", tipo: "lectura", tipo_display: "Lectura", url: "/api/v1/campus/materiales/4/archivo/", es_archivo: true, tamanio_bytes: 1572864 },
    ] },
    { id: 2, titulo: "Cátedra B", descripcion: "", disponible: false, disponible_desde: "2027-06-01", materiales: [] },
  ],
};

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/mi-formacion/7"]}>
      <Routes>
        <Route path="/mi-formacion/:edicionId" element={<MiFormacion />} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Mi formación", () => {
  beforeEach(() => vi.clearAllMocks());

  it("test_should_show_calendar_recordings_material_and_whatsapp", async () => {
    campusApi.miFormacion.mockResolvedValue({ data: DATOS });
    renderizar();

    expect(await screen.findByRole("heading", { name: "Formación en Telar" })).toBeInTheDocument();
    expect(campusApi.miFormacion).toHaveBeenCalledWith("7");
    expect(screen.getByRole("link", { name: "Grupo de WhatsApp para dudas" })).toHaveAttribute("href", "https://chat.whatsapp.com/grupo");
    expect(screen.getByRole("link", { name: "Entrar a la clase" })).toHaveAttribute("href", "https://meet.google.com/b");
    expect(screen.getAllByRole("link", { name: "Entrar a la clase" })).toHaveLength(1);
    expect(screen.getByText("Suspendida")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ver grabación" })).toHaveAttribute("href", "https://drive.google.com/grabacion");
    expect(screen.getByRole("link", { name: "Lectura 1" })).toHaveAttribute("href", "https://drive.google.com/l1");
    expect(screen.getByText(/Disponible desde el/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Apunte de urdido" })).toHaveAttribute("href", "/api/v1/campus/materiales/4/archivo/");
    expect(screen.getByText(/Descargar · 1,5 MB/)).toBeInTheDocument();
  });

  it("test_should_show_the_weekly_program_even_for_a_module_whose_material_is_not_open", async () => {
    const user = userEvent.setup();
    const semanas = [
      { titulo: "Semana 9 · 6 hs", contenidos: ["Cát. A: fundamentos de faz de trama", "Cát. C: alfabetización visual"] },
      { titulo: "Semana 10 · Presencial", contenidos: [] },
    ];
    campusApi.miFormacion.mockResolvedValue({
      data: { ...DATOS, modulos: [DATOS.modulos[0], { ...DATOS.modulos[1], semanas }] },
    });
    renderizar();

    expect(await screen.findByRole("heading", { name: "Programa semana a semana" })).toBeInTheDocument();
    expect(screen.getAllByRole("heading", { name: "Cátedra B" })).toHaveLength(2);
    const contenido = screen.getByText("Cát. A: fundamentos de faz de trama");
    expect(contenido).not.toBeVisible();
    await user.click(screen.getByText(/Semana 9 · 6 hs/));
    expect(contenido).toBeVisible();
    expect(screen.getByText(/Semana 10 · Presencial/)).toBeInTheDocument();
  });

  it("test_should_not_show_the_weekly_program_when_no_module_has_weeks", async () => {
    campusApi.miFormacion.mockResolvedValue({ data: DATOS });
    renderizar();
    await screen.findByRole("heading", { name: "Formación en Telar" });
    expect(screen.queryByRole("heading", { name: "Programa semana a semana" })).not.toBeInTheDocument();
  });

  it("test_should_explain_when_the_enrollment_is_not_confirmed", async () => {
    campusApi.miFormacion.mockRejectedValue({ response: { status: 404 } });
    renderizar();
    expect(await screen.findByText(/inscripción confirmada/)).toBeInTheDocument();
  });
});
