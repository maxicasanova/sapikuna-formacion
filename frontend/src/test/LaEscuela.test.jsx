import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import EditarEscuela from "../pages/EditarEscuela";
import LaEscuela from "../pages/LaEscuela";
import { usuario } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { institucional: vi.fn() } }));
vi.mock("../api/oferta", () => ({ paginaEscuelaApi: { obtener: vi.fn(), guardar: vi.fn() } }));
vi.mock("../api/archivos", () => ({ archivosApi: { subirFoto: vi.fn() }, LIMITE_FOTO: 15 * 1024 * 1024 }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { archivosApi } from "../api/archivos";
import { paginaEscuelaApi } from "../api/oferta";
import { publicoApi } from "../api/publico";

const CONTENIDO = {
  titulo: "Sapikuna: raíces que se tejen",
  bajada: "Sapikuna significa raíces en quechua.",
  foto_portada: "",
  foto_portada_alt: "",
  historia: { titulo: "Nuestra historia", parrafos: ["Empezó en 2010."] },
  objetivos: { titulo: "Qué nos mueve", items: ["Fomentar la creación"] },
  lineas: { titulo: "", intro: "", items: [] },
  trayectoria: { titulo: "Recorrido", hitos: [{ anio: "2019", titulo: "Cuore di donna", texto: "Salerno, Italia" }] },
  galeria: { titulo: "Galería", fotos: [] },
};

function renderizar(ruta) {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <Routes>
        <Route path="/escuela" element={<LaEscuela />} />
        <Route path="/panel/escuela" element={<RutaConPermiso permiso="puede_editar_pagina"><EditarEscuela /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("La escuela", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: null, cargando: false, logout: vi.fn() };
    publicoApi.institucional.mockResolvedValue({ data: { escuela: { nombre: "Sapikuna" }, contenido: CONTENIDO } });
    paginaEscuelaApi.obtener.mockResolvedValue({ data: { contenido: CONTENIDO } });
    paginaEscuelaApi.guardar.mockImplementation((contenido) => Promise.resolve({ data: { contenido } }));
  });

  it("test_should_show_history_goals_and_timeline_and_hide_empty_sections_when_public", async () => {
    renderizar("/escuela");

    expect(await screen.findByRole("heading", { name: "Sapikuna: raíces que se tejen" })).toBeInTheDocument();
    expect(publicoApi.institucional).toHaveBeenCalledWith("sapikuna");
    expect(screen.getByText("Empezó en 2010.")).toBeInTheDocument();
    expect(screen.getByText("Fomentar la creación")).toBeInTheDocument();
    expect(screen.getByText("Cuore di donna")).toBeInTheDocument();
    // Sin líneas de acción ni fotos, esas secciones no aparecen.
    expect(screen.queryByRole("heading", { name: "Galería" })).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Tres líneas de acción" })).not.toBeInTheDocument();
  });

  it("test_should_show_gallery_videos_without_tracking_cookies_when_there_are_no_photos", async () => {
    const galeria = { titulo: "", fotos: [], videos: [{ link: "https://youtu.be/LXIXKJcUxtk", titulo: "Canción de Sapikuna" }] };
    publicoApi.institucional.mockResolvedValue({ data: { escuela: { nombre: "Sapikuna" }, contenido: { ...CONTENIDO, galeria } } });
    renderizar("/escuela");
    expect(await screen.findByRole("heading", { name: "Galería" })).toBeInTheDocument();
    expect(screen.getByTitle("Canción de Sapikuna").getAttribute("src")).toContain("https://www.youtube-nocookie.com/embed/LXIXKJcUxtk");
  });

  it("test_should_send_the_video_link_and_show_its_error_when_it_is_not_from_youtube", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_editar_pagina: true }), cargando: false, logout: vi.fn() };
    paginaEscuelaApi.guardar.mockRejectedValue({
      response: { status: 400, data: { errors: { galeria: { videos: { 0: { link: ["Pegá un link de un video de YouTube."] } } } } } },
    });
    renderizar("/panel/escuela");

    await user.click(await screen.findByRole("button", { name: "+ Agregar video" }));
    await user.click(screen.getByRole("button", { name: "+ Agregar video" }));
    // El primer renglón queda vacío: no se manda, y el error se ve en el que sigue.
    await user.type(screen.getByLabelText("Link de YouTube 2"), "https://vimeo.com/1");
    await user.click(screen.getByRole("button", { name: "Guardar la página" }));

    expect(paginaEscuelaApi.guardar.mock.calls[0][0].galeria.videos).toEqual([{ link: "https://vimeo.com/1", titulo: "" }]);
    expect(await screen.findByText("Galería › videos › 1 › link: Pegá un link de un video de YouTube.")).toBeInTheDocument();
  });

  it("test_should_show_an_error_when_the_page_cannot_be_loaded", async () => {
    publicoApi.institucional.mockRejectedValue(new Error("red"));
    renderizar("/escuela");
    expect(await screen.findByRole("alert")).toHaveTextContent("No pudimos cargar la página");
  });

  it("test_should_not_open_the_editor_when_the_user_lacks_the_page_permission", () => {
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    renderizar("/panel/escuela");
    expect(screen.getByText("inicio")).toBeInTheDocument();
    expect(paginaEscuelaApi.obtener).not.toHaveBeenCalled();
  });

  it("test_should_save_a_new_milestone_and_a_gallery_photo_when_editing", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_editar_pagina: true }), cargando: false, logout: vi.fn() };
    archivosApi.subirFoto.mockResolvedValue({ data: { id: "f1", url: "/api/v1/publico/fotos/f1/" } });
    renderizar("/panel/escuela");

    await user.click(await screen.findByRole("button", { name: "+ Agregar hito" }));
    const anios = screen.getAllByLabelText("Año");
    fireEvent.change(anios[1], { target: { value: "2025" } });
    await user.click(screen.getByRole("button", { name: "+ Agregar foto" }));
    await user.upload(screen.getByLabelText("Archivo de Foto 1"), new File(["jpg"], "tapiz.jpg", { type: "image/jpeg" }));
    fireEvent.change(screen.getByLabelText("Descripción (se muestra debajo)"), { target: { value: "Tapiz de faz de trama" } });
    await user.click(screen.getByRole("button", { name: "Guardar la página" }));

    const enviado = paginaEscuelaApi.guardar.mock.calls[0][0];
    expect(enviado.trayectoria.hitos.map((h) => h.anio)).toEqual(["2019", "2025"]);
    expect(enviado.galeria.fotos).toEqual([{ foto: "/api/v1/publico/fotos/f1/", alt: "Tapiz de faz de trama" }]);
    expect(await screen.findByText("Guardado. Ya se ve en la página.")).toBeInTheDocument();
  });

  it("test_should_warn_before_overwriting_when_the_stored_content_is_invalid", async () => {
    auth.valor = { usuario: usuario({ puede_editar_pagina: true }), cargando: false, logout: vi.fn() };
    paginaEscuelaApi.obtener.mockResolvedValue({ data: { contenido: CONTENIDO, contenido_invalido: true } });
    renderizar("/panel/escuela");
    expect(await screen.findByRole("alert")).toHaveTextContent("no se pudo leer");
  });

  it("test_should_list_a_nested_timeline_error_when_saving_fails", async () => {
    const user = userEvent.setup();
    auth.valor = { usuario: usuario({ puede_editar_pagina: true }), cargando: false, logout: vi.fn() };
    paginaEscuelaApi.guardar.mockRejectedValue({
      response: { status: 400, data: { errors: { trayectoria: { hitos: { 0: { anio: ["Demasiado largo."] } } } } } },
    });
    renderizar("/panel/escuela");

    await user.click(await screen.findByRole("button", { name: "Guardar la página" }));

    expect(await screen.findByText("Recorrido › hitos › 1 › año: Demasiado largo.")).toBeInTheDocument();
  });
});
