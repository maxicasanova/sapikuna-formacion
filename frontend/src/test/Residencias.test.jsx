import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import { SitioProvider } from "../context/SitioContext";
import PanelResidencias from "../pages/PanelResidencias";
import Residencias from "../pages/Residencias";
import { usuario } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { residencias: vi.fn(), anotarse: vi.fn(), portada: vi.fn() } }));
vi.mock("../api/residencias", () => ({ residenciasApi: { listar: vi.fn(), crear: vi.fn(), actualizar: vi.fn(), borrar: vi.fn() } }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { publicoApi } from "../api/publico";
import { residenciasApi } from "../api/residencias";

const TAFI = { id: 5, nombre: "Residencia en Tafí", descripcion: "Tres días de telar", lugar: "Tafí del Valle", fecha: "" };

function renderizar(ruta) {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <SitioProvider>
        <Routes>
          <Route path="/residencias" element={<Residencias />} />
          <Route path="/panel/residencias" element={<RutaConPermiso permiso="puede_gestionar_oferta"><PanelResidencias /></RutaConPermiso>} />
          <Route path="/" element={<p>inicio</p>} />
        </Routes>
      </SitioProvider>
    </MemoryRouter>
  );
}

describe("Residencias", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: null, cargando: false, logout: vi.fn() };
    publicoApi.portada.mockResolvedValue({ data: { escuela: {} } });
    publicoApi.residencias.mockResolvedValue({ data: [TAFI] });
    residenciasApi.listar.mockResolvedValue({ data: [{ ...TAFI, visible: true, orden: 0 }] });
  });

  it("test_should_sign_up_for_that_residency_when_interested", async () => {
    const user = userEvent.setup();
    publicoApi.anotarse.mockResolvedValue({ data: { ok: true } });
    renderizar("/residencias");

    expect(await screen.findByText("Fecha a confirmar · Tafí del Valle")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Me interesa: Residencia en Tafí" }));
    expect(screen.getByLabelText("Nombre")).toHaveFocus();
    await user.type(screen.getByLabelText("Nombre"), "Ana");
    await user.type(screen.getByLabelText("Email"), "ana@example.com");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Me interesa" }));

    expect(publicoApi.anotarse).toHaveBeenCalledWith("sapikuna", expect.objectContaining({ email: "ana@example.com", acepta: true, residencia: 5 }));
    expect(await screen.findByRole("status")).toHaveTextContent("novedades de Residencia en Tafí");
  });

  it("test_should_say_so_when_the_residency_is_no_longer_published", async () => {
    const user = userEvent.setup();
    publicoApi.anotarse.mockRejectedValue({ response: { status: 400, data: { code: "validacion", detail: "Revisá.", errors: { residencia: ["Esa residencia ya no está publicada."] } } } });
    renderizar("/residencias");

    await user.click(await screen.findByRole("button", { name: "Me interesa: Residencia en Tafí" }));
    await user.type(screen.getByLabelText("Nombre"), "Ana");
    await user.type(screen.getByLabelText("Email"), "ana@example.com");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Me interesa" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("ya no está publicada");
  });

  it("test_should_show_an_empty_message_or_an_error_instead_of_a_blank_page", async () => {
    publicoApi.residencias.mockResolvedValueOnce({ data: [] });
    const { unmount } = renderizar("/residencias");
    expect(await screen.findByText(/Pronto vas a ver/)).toBeInTheDocument();
    unmount();
    publicoApi.residencias.mockRejectedValueOnce(new Error("red"));
    renderizar("/residencias");
    expect(await screen.findByRole("alert")).toHaveTextContent("No pudimos cargar");
  });

  it("test_should_show_the_menu_item_and_instagram_links_only_when_the_school_has_them", async () => {
    const { unmount } = renderizar("/residencias");
    await screen.findByText("Tres días de telar");
    expect(screen.queryByRole("link", { name: "Residencias" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Instagram/ })).not.toBeInTheDocument();
    unmount();

    publicoApi.portada.mockResolvedValue({
      data: { escuela: { hay_residencias: true, instagram_formacion: null, instagram_taller: "https://www.instagram.com/taller/" } },
    });
    renderizar("/residencias");
    expect(await screen.findByRole("link", { name: "Residencias" })).toHaveAttribute("href", "/residencias");
    expect(screen.getByRole("link", { name: "Instagram del taller" })).toHaveAttribute("href", "https://www.instagram.com/taller/");
    expect(screen.queryByRole("link", { name: "Instagram de la formación" })).not.toBeInTheDocument();
  });

  it("test_should_not_open_the_panel_without_the_offer_permission", () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true }), cargando: false, logout: vi.fn() };
    renderizar("/panel/residencias");
    expect(screen.getByText("inicio")).toBeInTheDocument();
    expect(residenciasApi.listar).not.toHaveBeenCalled();
  });

  it("test_should_create_a_hidden_residency_and_explain_why_it_cannot_be_deleted", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    residenciasApi.crear.mockImplementation((datos) => Promise.resolve({ data: { id: 9, orden: 0, ...datos } }));
    residenciasApi.borrar.mockRejectedValue({ response: { status: 409, data: { code: "residencia_con_interesadas", detail: "Ya hay personas anotadas en esta residencia." } } });
    renderizar("/panel/residencias");

    await user.click(await screen.findByRole("button", { name: "+ Nueva residencia" }));
    const nueva = screen.getByRole("form", { name: "Nueva residencia" });
    await user.type(within(nueva).getByLabelText("Nombre"), "Especialización");
    await user.click(within(nueva).getByRole("button", { name: "Crear residencia" }));
    expect(residenciasApi.crear).toHaveBeenCalledWith({ nombre: "Especialización", fecha: "", lugar: "", descripcion: "", visible: false });
    expect(await screen.findByRole("form", { name: "Especialización" })).toBeInTheDocument();
    expect(publicoApi.portada).toHaveBeenCalledTimes(2); // el menú se actualiza sin recargar

    const tafi = screen.getByRole("form", { name: "Residencia en Tafí" });
    await user.click(within(tafi).getByRole("button", { name: "Borrar" }));
    expect(residenciasApi.borrar).not.toHaveBeenCalled();
    await user.click(within(tafi).getByRole("button", { name: "Sí, borrar" }));
    expect(await within(tafi).findByRole("alert")).toHaveTextContent("Ya hay personas anotadas");
  });
});
