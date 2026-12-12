import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import Landing from "../pages/Landing";
import { EDICION } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { edicion: vi.fn(), portada: vi.fn() } }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ usuario: null, logout: vi.fn() }) }));

import { publicoApi } from "../api/publico";

const VACIA = {
  etiqueta: "", chips: [], foto_portada: "", foto_portada_alt: "", credenciales: [],
  modalidad: { titulo: "", intro: "", items: [] },
  programa: { titulo: "", intro: "", bloques: [] },
  direccion: { etiqueta: "", nombre: "", parrafos: [], foto: "", foto_alt: "" },
  valores: { titulo: "", intro: "", requisitos: "" },
  cierre: { titulo: "", texto: "" },
};

const PAGINA = {
  ...VACIA,
  etiqueta: "DIPLOMATURA",
  foto_portada: "https://fotos.example.com/tapiz.jpg",
  foto_portada_alt: "Tapiz en el telar",
  credenciales: [{ titulo: "Desde 2010", texto: "Taller de telar" }],
  programa: { titulo: "Qué vas a aprender", intro: "", bloques: [{ etiqueta: "CÁTEDRA A", titulo: "Taller proyectual", temas: ["Urdido"] }] },
  direccion: { etiqueta: "DIRECCIÓN ACADÉMICA", nombre: "Prof. Marisa Taborelli", parrafos: ["Docente y artista textil."], foto: "", foto_alt: "" },
  cierre: { titulo: "Reservá tu lugar", texto: "" },
};

function renderizar() {
  return render(
    <MemoryRouter>
      <Landing />
    </MemoryRouter>
  );
}

function portada(pagina = PAGINA, slug = EDICION.slug) {
  publicoApi.portada.mockResolvedValue({ data: { escuela: { nombre: "Sapikuna", email_contacto: "hola@sapikuna.com" }, edicion_destacada: slug, pagina } });
}

describe("Landing", () => {
  beforeEach(() => vi.clearAllMocks());

  it("test_should_show_plans_and_the_editable_texts_and_link_to_enrollment", async () => {
    portada();
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    renderizar();

    expect(await screen.findByText("ARS 670.000")).toBeInTheDocument();
    expect(publicoApi.edicion).toHaveBeenCalledWith("diplomatura-2027");
    expect(screen.getByText("6 × ARS 100.000")).toBeInTheDocument();
    const botones = screen.getAllByRole("link", { name: "Inscribirme" });
    expect(botones[0]).toHaveAttribute("href", "/inscripcion/diplomatura-2027");
    expect(screen.getByText("Taller proyectual")).toBeInTheDocument();
    expect(screen.getByText("Prof. Marisa Taborelli")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Tapiz en el telar" })).toHaveAttribute("src", "https://fotos.example.com/tapiz.jpg");
  });

  it("test_should_hide_empty_sections", async () => {
    portada(VACIA);
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    renderizar();

    await screen.findByText("ARS 670.000");
    expect(screen.queryByText("Qué vas a aprender")).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Ver el programa" })).not.toBeInTheDocument();
  });

  it("test_should_hide_enrollment_buttons_when_enrollment_is_closed", async () => {
    portada();
    publicoApi.edicion.mockResolvedValue({ data: { ...EDICION, inscripcion_abierta: false } });
    renderizar();

    expect((await screen.findAllByText("La inscripción todavía no está abierta")).length).toBeGreaterThan(0);
    expect(screen.queryByRole("link", { name: "Inscribirme" })).not.toBeInTheDocument();
  });

  it("test_should_announce_the_next_cohort_when_none_is_featured", async () => {
    portada(VACIA, null);
    renderizar();

    expect(await screen.findByText(/Pronto anunciamos la próxima formación/)).toBeInTheDocument();
    expect(publicoApi.edicion).not.toHaveBeenCalled();
  });

  it("test_should_show_an_error_when_the_home_data_fails_to_load", async () => {
    publicoApi.portada.mockRejectedValue({ response: { status: 500 } });
    renderizar();

    expect(await screen.findByText(/No pudimos cargar la página/)).toBeInTheDocument();
    expect(screen.queryByText(/Pronto anunciamos/)).not.toBeInTheDocument();
  });
});
