import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import Landing from "../pages/Landing";
import { EDICION } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { edicion: vi.fn(), portada: vi.fn(), anotarse: vi.fn() } }));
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

function portada(pagina = PAGINA, slug = EDICION.slug, whatsapp_link = null) {
  publicoApi.portada.mockResolvedValue({
    data: { escuela: { nombre: "Sapikuna", email_contacto: "hola@sapikuna.com", whatsapp_link }, edicion_destacada: slug, pagina },
  });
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

  it("test_should_sign_up_to_be_notified_when_enrollment_is_closed", async () => {
    const user = userEvent.setup();
    portada();
    publicoApi.edicion.mockResolvedValue({ data: { ...EDICION, inscripcion_abierta: false } });
    publicoApi.anotarse.mockResolvedValue({ data: { ok: true } });
    renderizar();

    expect((await screen.findAllByRole("link", { name: "Avisame cuando abra" }))[0]).toHaveAttribute("href", "#avisame");
    const form = screen.getByRole("form", { name: "Avisame cuando abra la inscripción" });
    await user.type(within(form).getByLabelText("Nombre"), "Ana Pérez");
    await user.type(within(form).getByLabelText("Email"), "ana@example.com");
    await user.click(within(form).getByRole("checkbox"));
    await user.click(within(form).getByRole("button", { name: "Avisame" }));

    expect(publicoApi.anotarse).toHaveBeenCalledWith("sapikuna", { nombre: "Ana Pérez", email: "ana@example.com", acepta: true, sitio_web: "", motivo: "apertura" });
    expect(await screen.findByText(/Te vamos a escribir a ana@example.com/)).toBeInTheDocument();
  });

  it("test_should_hide_the_signup_form_when_enrollment_is_open", async () => {
    portada();
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    renderizar();
    await screen.findByText("ARS 670.000");
    expect(screen.queryByRole("form", { name: "Avisame cuando abra la inscripción" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Consultar por WhatsApp" })).not.toBeInTheDocument();
  });

  it("test_should_show_the_whatsapp_button_only_when_the_school_has_a_number", async () => {
    portada(PAGINA, EDICION.slug, "https://wa.me/5493815551234");
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    renderizar();

    await screen.findByText("ARS 670.000");
    const botones = screen.getAllByRole("link", { name: "Consultar por WhatsApp" });
    expect(botones).toHaveLength(2); // en la portada y el flotante
    const boton = botones[0];
    expect(boton.getAttribute("href")).toMatch(/^https:\/\/wa\.me\/5493815551234\?text=/);
    expect(decodeURIComponent(boton.getAttribute("href"))).toContain(EDICION.curso.nombre);
  });

  it("test_should_ask_for_information_from_the_top_when_enrollment_is_open", async () => {
    const user = userEvent.setup();
    portada();
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    publicoApi.anotarse.mockResolvedValue({ data: { ok: true } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Quiero recibir información" }));
    const modal = screen.getByTestId("modal-informacion");
    await user.type(within(modal).getByLabelText("Nombre"), "Ana Pérez");
    await user.type(within(modal).getByLabelText("Email"), "ana@example.com");
    await user.click(within(modal).getByRole("checkbox"));
    await user.click(within(modal).getByRole("button", { name: "Quiero recibir información" }));

    expect(publicoApi.anotarse).toHaveBeenCalledWith("sapikuna", expect.objectContaining({ motivo: "informacion", email: "ana@example.com" }));
    expect(await within(modal).findByText(/con información y novedades/)).toBeInTheDocument();
  });

  it("test_should_not_show_the_information_button_when_enrollment_is_closed", async () => {
    portada();
    publicoApi.edicion.mockResolvedValue({ data: { ...EDICION, inscripcion_abierta: false } });
    renderizar();
    await screen.findAllByRole("link", { name: "Avisame cuando abra" });
    expect(screen.queryByRole("button", { name: "Quiero recibir información" })).not.toBeInTheDocument();
  });
});
