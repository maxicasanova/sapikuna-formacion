import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import EditarPagina from "../pages/EditarPagina";
import { usuario } from "./datos";

vi.mock("../api/oferta", () => ({ paginaApi: { cursos: vi.fn(), obtener: vi.fn(), guardar: vi.fn() } }));
vi.mock("../api/archivos", () => ({ archivosApi: { subirFoto: vi.fn() }, LIMITE_FOTO: 15 * 1024 * 1024 }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { archivosApi } from "../api/archivos";
import { paginaApi } from "../api/oferta";

const CONTENIDO = {
  etiqueta: "DIPLOMATURA", chips: ["Híbrida"], foto_portada: "", foto_portada_alt: "",
  credenciales: [{ titulo: "Desde 2010", texto: "Taller" }, { titulo: "Sello", texto: "IDEP" }],
  modalidad: { titulo: "", intro: "", items: [] },
  programa: { titulo: "Programa", intro: "", bloques: [{ etiqueta: "CÁTEDRA A", titulo: "Taller", temas: ["Urdido", "Montaje"] }] },
  direccion: { etiqueta: "", nombre: "Marisa", parrafos: ["Uno"], cita: "", distinciones: ["Mujer Tucu-Humana"], foto: "", foto_alt: "" },
  valores: { titulo: "", intro: "", requisitos: "" },
  cierre: { titulo: "", texto: "" },
};

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/panel/pagina"]}>
      <Routes>
        <Route path="/panel/pagina" element={<RutaConPermiso permiso="puede_editar_pagina"><EditarPagina /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Editar página principal", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: usuario({ puede_editar_pagina: true }), cargando: false, logout: vi.fn() };
    paginaApi.cursos.mockResolvedValue({ data: [{ id: 1, nombre: "Diplomatura", publicado: true, destacado: true }] });
    paginaApi.obtener.mockResolvedValue({ data: { curso: 1, contenido: CONTENIDO } });
    paginaApi.guardar.mockImplementation((_, contenido) => Promise.resolve({ data: { curso: 1, contenido } }));
  });

  it("test_should_not_exist_without_the_page_permission", () => {
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_edit_reorder_and_save_the_whole_page", async () => {
    const user = userEvent.setup();
    renderizar();

    const temas = await screen.findByLabelText("Temas (uno por línea)");
    expect(temas).toHaveValue("Urdido\nMontaje");
    fireEvent.change(temas, { target: { value: "Urdido\nMontaje\nTerminaciones" } });
    await user.click(screen.getByRole("button", { name: "Bajar Credencial 1" }));
    await user.click(screen.getByRole("button", { name: "Quitar Destacados 1" }));
    fireEvent.change(screen.getByLabelText("Cita destacada (sin comillas)"), { target: { value: "El texto se hace trama" } });
    // El último "+ Agregar" del formulario es el de Reconocimientos.
    await user.click(screen.getAllByRole("button", { name: "+ Agregar" }).at(-1));
    fireEvent.change(screen.getByLabelText("Reconocimiento 2"), { target: { value: "Doctora Honoris Causa" } });
    await user.click(screen.getByRole("button", { name: "Guardar la página" }));

    const [curso, enviado] = paginaApi.guardar.mock.calls[0];
    expect(curso).toBe(1);
    expect(enviado.programa.bloques[0].temas).toEqual(["Urdido", "Montaje", "Terminaciones"]);
    expect(enviado.credenciales.map((c) => c.titulo)).toEqual(["Sello", "Desde 2010"]);
    expect(enviado.chips).toEqual([]);
    expect(enviado.direccion.cita).toBe("El texto se hace trama");
    expect(enviado.direccion.distinciones).toEqual(["Mujer Tucu-Humana", "Doctora Honoris Causa"]);
    expect(await screen.findByText("Guardado. Ya se ve en la página.")).toBeInTheDocument();
  });

  it("test_should_mark_the_nested_field_with_its_error", async () => {
    const user = userEvent.setup();
    paginaApi.guardar.mockRejectedValue({
      response: { status: 400, data: { code: "validacion", errors: { direccion: { foto: ["Usá un link que empiece con https://"] } } } },
    });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Guardar la página" }));

    expect(await screen.findByText("Usá un link que empiece con https://")).toBeInTheDocument();
    expect(screen.getByText("Revisá los campos marcados.")).toBeInTheDocument();
  });

  it("test_should_list_errors_of_list_items_that_have_no_field_of_their_own", async () => {
    const user = userEvent.setup();
    paginaApi.guardar.mockRejectedValue({
      response: { status: 400, data: { errors: { credenciales: { 1: { titulo: ["Asegúrese de que este campo no tenga más de 120 caracteres."] } } } } },
    });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Guardar la página" }));

    expect(await screen.findByText("Credenciales › 2 › título: Asegúrese de que este campo no tenga más de 120 caracteres.")).toBeInTheDocument();
  });

  it("test_should_upload_the_cover_photo_and_save_its_platform_url", async () => {
    const user = userEvent.setup();
    archivosApi.subirFoto.mockResolvedValue({ data: { id: "f1", url: "/api/v1/publico/fotos/f1/" } });
    renderizar();

    const foto = new File(["jpg"], "tapiz.jpg", { type: "image/jpeg" });
    await user.upload(await screen.findByLabelText("Archivo de Foto de portada"), foto);
    await user.click(screen.getByRole("button", { name: "Guardar la página" }));

    expect(archivosApi.subirFoto).toHaveBeenCalledWith(foto);
    expect(paginaApi.guardar.mock.calls[0][1].foto_portada).toBe("/api/v1/publico/fotos/f1/");
  });
});
