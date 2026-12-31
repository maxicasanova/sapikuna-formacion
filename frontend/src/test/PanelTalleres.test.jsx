import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import PanelTalleres from "../pages/PanelTalleres";
import { usuario } from "./datos";

vi.mock("../api/talleres", () => ({
  talleresApi: {},
  accesosApi: {},
  talleresEscuelaApi: {
    listar: vi.fn(), crear: vi.fn(), actualizar: vi.fn(), packs: vi.fn(), lecciones: vi.fn(), materiales: vi.fn(),
    crearLeccion: vi.fn(), actualizarLeccion: vi.fn(), borrarLeccion: vi.fn(), crearMaterial: vi.fn(), borrarMaterial: vi.fn(),
    subirArchivo: vi.fn(), crearPack: vi.fn(), actualizarPack: vi.fn(), borrarPack: vi.fn(),
  },
}));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { talleresEscuelaApi } from "../api/talleres";

const TALLER = {
  id: 1, nombre: "Caracolillo", slug: "caracolillo", bajada: "", descripcion: "", nivel: 2, requisitos: "",
  video_presentacion: "", precio: "35000.00", moneda: "ARS", publicado: false, orden: 0, cantidad_clases: 0, cantidad_accesos: 0,
};

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/panel/talleres"]}>
      <Routes>
        <Route path="/panel/talleres" element={<RutaConPermiso permiso="puede_gestionar_talleres"><PanelTalleres /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Panel de talleres", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    talleresEscuelaApi.listar.mockResolvedValue({ data: [TALLER] });
    talleresEscuelaApi.packs.mockResolvedValue({ data: [] });
    talleresEscuelaApi.lecciones.mockResolvedValue({ data: [] });
    talleresEscuelaApi.materiales.mockResolvedValue({ data: [] });
  });

  it("test_should_not_exist_without_permission_to_manage_workshops", () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_create_a_workshop_with_a_slug_from_its_name", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_gestionar_talleres: true }), cargando: false, logout: vi.fn() };
    talleresEscuelaApi.crear.mockResolvedValue({ data: { ...TALLER, id: 2, nombre: "Ñandutí básico", slug: "nandutí-basico" } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Nuevo taller" }));
    await user.type(screen.getByLabelText("Nombre"), "Ñandutí básico");
    expect(screen.getByLabelText("Dirección (talleres/…)")).toHaveValue("nanduti-basico");
    await user.click(screen.getByRole("button", { name: "Crear taller" }));

    expect(talleresEscuelaApi.crear).toHaveBeenCalledWith(expect.objectContaining({ nombre: "Ñandutí básico", slug: "nanduti-basico", precio: null, nivel: 1 }));
  });

  it("test_should_add_a_class_with_the_youtube_link", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_gestionar_talleres: true }), cargando: false, logout: vi.fn() };
    talleresEscuelaApi.crearLeccion.mockResolvedValue({ data: { id: 5 } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Editar Caracolillo" }));
    await user.type(await screen.findByLabelText("Título de la clase"), "Urdido");
    await user.type(screen.getByLabelText("Link del video (YouTube, no listado)"), "https://youtu.be/LXIXKJcUxtk");
    await user.click(screen.getByRole("button", { name: "Agregar clase" }));

    expect(talleresEscuelaApi.crearLeccion).toHaveBeenCalledWith(
      expect.objectContaining({ taller: 1, titulo: "Urdido", video: "https://youtu.be/LXIXKJcUxtk" })
    );
    expect(talleresEscuelaApi.crearLeccion.mock.calls[0][0]).not.toHaveProperty("orden");
  });

  it("test_should_send_the_whole_new_order_when_moving_a_class", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_gestionar_talleres: true }), cargando: false, logout: vi.fn() };
    talleresEscuelaApi.lecciones.mockResolvedValue({
      data: [
        { id: 10, titulo: "A", video: "AAAAAAAAAAA", orden: 2 },
        { id: 11, titulo: "B", video: "BBBBBBBBBBB", orden: 2 },
        { id: 12, titulo: "C", video: "CCCCCCCCCCC", orden: 3 },
      ],
    });
    talleresEscuelaApi.reordenarLecciones = vi.fn().mockResolvedValue({ data: [] });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Editar Caracolillo" }));
    await user.click(await screen.findByRole("button", { name: "Subir C" }));
    expect(talleresEscuelaApi.reordenarLecciones).toHaveBeenCalledWith(1, [10, 12, 11]);
  });

  it("test_should_not_link_to_requests_without_permission_to_see_enrollments", async () => {
    auth.valor = { usuario: usuario({ puede_gestionar_talleres: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(await screen.findByRole("button", { name: "Editar Caracolillo" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Pedidos y accesos/ })).not.toBeInTheDocument();
  });
});
