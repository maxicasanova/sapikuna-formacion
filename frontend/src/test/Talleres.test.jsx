import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import MiTaller from "../pages/MiTaller";
import PackTalleres from "../pages/PackTalleres";
import PedidosTalleres from "../pages/PedidosTalleres";
import Taller from "../pages/Taller";
import Talleres from "../pages/Talleres";
import { usuario } from "./datos";

vi.mock("../api/talleres", () => ({
  talleresApi: { catalogo: vi.fn(), taller: vi.fn(), pack: vi.fn(), solicitar: vi.fn(), mios: vi.fn(), miTaller: vi.fn() },
  accesosApi: { listar: vi.fn(), talleres: vi.fn(), dar: vi.fn(), quitar: vi.fn(), exportar: vi.fn(), solicitudes: vi.fn(), atender: vi.fn() },
  talleresEscuelaApi: {},
}));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { accesosApi, talleresApi } from "../api/talleres";

const CARACOLILLO = {
  id: 1, nombre: "Caracolillo en faz de trama", slug: "caracolillo", bajada: "Técnica andina", nivel: 2,
  requisitos: "Saber urdir", precio: "35000.00", moneda: "ARS", video_presentacion: "LXIXKJcUxtk",
  cantidad_clases: 2, duracion_total_minutos: 110, descripcion: "Todo el taller",
  clases: [{ titulo: "Urdido", duracion_minutos: 50 }, { titulo: "Tejido", duracion_minutos: 60 }],
  packs: [{ nombre: "Pack andino", slug: "andino", precio: "60000.00" }],
};

function en(ruta, path, elemento) {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <Routes>
        <Route path={path} element={elemento} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  auth.valor = { usuario: null, cargando: false, logout: vi.fn() };
});

describe("Catálogo público", () => {
  it("test_should_show_workshops_with_level_and_price_and_packs", async () => {
    talleresApi.catalogo.mockResolvedValue({
      data: {
        talleres: [CARACOLILLO, { ...CARACOLILLO, id: 2, slug: "otro", nombre: "Otro", precio: null }],
        packs: [{ id: 9, nombre: "Pack andino", slug: "andino", precio: "60000.00", moneda: "ARS", talleres: [{ nombre: "Caracolillo en faz de trama" }, { nombre: "Otro" }] }],
      },
    });
    en("/talleres", "/talleres", <Talleres />);

    expect(await screen.findByRole("link", { name: "Caracolillo en faz de trama" })).toHaveAttribute("href", "/talleres/caracolillo");
    expect(screen.getAllByRole("img", { name: "Dificultad 2 de 4" }).length).toBe(2);
    expect(screen.getByText("ARS 35.000")).toBeInTheDocument();
    expect(screen.getByText("Consultá el precio")).toBeInTheDocument();
    expect(screen.getAllByText("2 clases · 1 h 50 min", { exact: false }).length).toBe(2);
    expect(screen.getByRole("link", { name: "Pack andino" })).toHaveAttribute("href", "/talleres/packs/andino");
  });
});

describe("Página de un taller", () => {
  it("test_should_send_a_request_with_the_workshop_slug_and_confirm", async () => {
    const user = userEvent.setup();
    talleresApi.taller.mockResolvedValue({ data: CARACOLILLO });
    talleresApi.solicitar.mockResolvedValue({ data: { ok: true } });
    en("/talleres/caracolillo", "/talleres/:slug", <Taller />);

    expect(await screen.findByRole("heading", { name: "Caracolillo en faz de trama" })).toBeInTheDocument();
    expect(screen.getByText("Saber urdir")).toBeInTheDocument();
    expect(screen.getByTitle("Presentación: Caracolillo en faz de trama")).toHaveAttribute(
      "src", expect.stringContaining("youtube-nocookie.com/embed/LXIXKJcUxtk")
    );
    const form = screen.getByRole("form", { name: "Quiero Caracolillo en faz de trama" });
    await user.type(within(form).getByLabelText("Nombre y apellido"), "Ana Pérez");
    await user.type(within(form).getByLabelText(/Email/), "ana@example.com");
    await user.click(within(form).getByRole("checkbox"));
    await user.click(within(form).getByRole("button", { name: "Enviar pedido" }));

    expect(talleresApi.solicitar).toHaveBeenCalledWith("sapikuna", expect.objectContaining({
      taller: "caracolillo", nombre: "Ana Pérez", email: "ana@example.com", pais: "Argentina", acepta: true, sitio_web: "",
    }));
    expect(talleresApi.solicitar.mock.calls[0][1]).not.toHaveProperty("precio");
    expect(await screen.findByText(/Recibimos tu pedido/)).toBeInTheDocument();
  });

  it("test_should_show_not_found_when_the_workshop_does_not_exist", async () => {
    talleresApi.taller.mockRejectedValue({ response: { status: 404 } });
    en("/talleres/nada", "/talleres/:slug", <Taller />);
    expect(await screen.findByText("No encontramos ese taller.")).toBeInTheDocument();
  });
});

describe("Pack", () => {
  it("test_should_show_the_separate_price_computed_by_the_backend_and_ask_for_the_pack", async () => {
    talleresApi.pack.mockResolvedValue({
      data: {
        id: 9, nombre: "Pack andino", slug: "andino", descripcion: "", precio: "60000.00", moneda: "ARS",
        precio_por_separado: "70000.00",
        talleres: [{ nombre: "Caracolillo", slug: "caracolillo", nivel: 2, precio: "35000.00" }, { nombre: "Otro", slug: "otro", nivel: 1, precio: "35000.00" }],
      },
    });
    en("/talleres/packs/andino", "/talleres/packs/:slug", <PackTalleres />);
    expect(await screen.findByText("Por separado: ARS 70.000")).toBeInTheDocument();
    expect(screen.getByRole("form", { name: "Quiero el Pack andino" })).toBeInTheDocument();
  });
});

describe("Mi taller", () => {
  it("test_should_play_the_chosen_class_and_list_its_material", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({}), cargando: false, logout: vi.fn() };
    talleresApi.miTaller.mockResolvedValue({
      data: {
        id: 1, nombre: "Caracolillo", slug: "caracolillo", email_consultas: "hola@sapikuna.com",
        lecciones: [
          { id: 1, titulo: "Urdido", descripcion: "", video: "AAAAAAAAAAA", duracion_minutos: 50, materiales: [] },
          { id: 2, titulo: "Tejido", descripcion: "", video: "BBBBBBBBBBB", duracion_minutos: 60,
            materiales: [{ id: 5, titulo: "Patrón", url: "/api/v1/talleres/materiales/5/archivo/", es_archivo: true, tamanio_bytes: 2048 }] },
        ],
        materiales: [],
      },
    });
    en("/mis-talleres/caracolillo", "/mis-talleres/:slug", <MiTaller />);

    expect(await screen.findByTitle("Urdido")).toHaveAttribute("src", expect.stringContaining("AAAAAAAAAAA"));
    await user.click(screen.getByRole("button", { name: /2\. Tejido/ }));
    expect(screen.getByTitle("Tejido")).toHaveAttribute("src", expect.stringContaining("BBBBBBBBBBB"));
    expect(screen.getByRole("link", { name: "Patrón" })).toHaveAttribute("href", "/api/v1/talleres/materiales/5/archivo/");
    expect(screen.getByRole("link", { name: "Consultar por email" })).toHaveAttribute("href", expect.stringContaining("mailto:hola@sapikuna.com"));
  });

  it("test_should_say_there_is_no_access_when_the_api_returns_404", async () => {
    auth.valor = { usuario: usuario({}), cargando: false, logout: vi.fn() };
    talleresApi.miTaller.mockRejectedValue({ response: { status: 404 } });
    en("/mis-talleres/x", "/mis-talleres/:slug", <MiTaller />);
    expect(await screen.findByText("No tenés acceso a este taller con esta cuenta.")).toBeInTheDocument();
  });
});

describe("Pedidos y accesos (panel)", () => {
  const SOLICITUD = {
    id: 7, que_pidio: "Caracolillo en faz de trama", talleres: [1], nombre: "Ana Pérez", email: "ana@example.com",
    pais: "Uruguay", ciudad: "Montevideo", mensaje: "", created_at: "2026-12-01T15:00:00Z", atendida_en: null, atendida_por: null,
  };
  const ACCESO = {
    id: 3, taller: { id: 1, nombre: "Caracolillo en faz de trama" },
    alumna: { email: "bea@example.com", nombre: "Bea", apellido: "", cuenta_activada: true },
    origen: "manual", origen_display: "Manual", otorgado_en: "2026-12-01T15:00:00Z", otorgado_por: "marisa@example.com", nota: "", revocado_en: null,
  };

  function renderizar() {
    return en(
      "/panel/talleres/solicitudes",
      "/panel/talleres/solicitudes",
      <RutaConPermiso permiso="puede_ver_inscripciones"><PedidosTalleres /></RutaConPermiso>
    );
  }

  beforeEach(() => {
    accesosApi.talleres.mockResolvedValue({ data: [{ id: 1, nombre: "Caracolillo en faz de trama", publicado: true }] });
    accesosApi.solicitudes.mockResolvedValue({ data: [SOLICITUD] });
    accesosApi.listar.mockResolvedValue({ data: [ACCESO] });
  });

  it("test_should_not_exist_without_permission_to_see_enrollments", () => {
    auth.valor = { usuario: usuario({ puede_gestionar_talleres: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_only_list_when_the_user_can_just_see", async () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(await screen.findByText("bea@example.com")).toBeInTheDocument();
    expect(screen.getByText("Ana Pérez", { exact: false })).toBeInTheDocument();
    expect(screen.queryByRole("form", { name: "Dar acceso" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Quitar acceso/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Dar acceso a/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Exportar CSV" })).not.toBeInTheDocument();
  });

  it("test_should_prefill_give_access_from_a_request_and_send_ids_only", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    accesosApi.dar.mockResolvedValue({ data: { email: "ana@example.com", cuenta_nueva: true, accesos_nuevos: [{ taller: { nombre: "Caracolillo en faz de trama" } }] } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Dar acceso a Ana Pérez" }));
    const form = screen.getByRole("form", { name: "Dar acceso" });
    expect(within(form).getByLabelText("Email")).toHaveValue("ana@example.com");
    expect(within(form).getByRole("checkbox", { name: /Caracolillo/ })).toBeChecked();
    await user.click(within(form).getByRole("button", { name: "Dar acceso" }));

    expect(accesosApi.dar).toHaveBeenCalledWith(expect.objectContaining({ email: "ana@example.com", talleres: [1], solicitud: 7, nombre: "Ana", apellido: "Pérez" }));
    expect(await screen.findByText(/Le mandamos un email para que elija su contraseña/)).toBeInTheDocument();
  });

  it("test_should_ask_before_removing_access", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true, puede_gestionar_inscripciones: true }), cargando: false, logout: vi.fn() };
    accesosApi.quitar.mockResolvedValue({ data: {} });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Quitar acceso de bea@example.com a Caracolillo en faz de trama" }));
    expect(accesosApi.quitar).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Sí, quitar" }));
    expect(accesosApi.quitar).toHaveBeenCalledWith(3);
  });
});
