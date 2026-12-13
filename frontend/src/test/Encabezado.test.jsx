import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import Encabezado from "../components/Encabezado";

const sesion = vi.hoisted(() => ({ usuario: null, logout: vi.fn() }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => sesion }));

const SIN_PERMISOS = {
  puede_ver_inscripciones: false,
  puede_editar_pagina: false,
  puede_gestionar_campus: false,
  puede_gestionar_talleres: false,
  puede_gestionar_oferta: false,
};

function renderizar() {
  return render(
    <MemoryRouter>
      <Encabezado />
    </MemoryRouter>
  );
}

describe("Encabezado", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sesion.usuario = null;
  });

  it("test_should_offer_login_and_no_admin_bar_when_nobody_is_logged_in", () => {
    renderizar();
    expect(screen.getByRole("link", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Administración" })).not.toBeInTheDocument();
  });

  it("test_should_show_the_student_name_and_her_links_inside_the_account_menu", () => {
    sesion.usuario = {
      email: "ana@example.com", first_name: "Ana", is_staff: false, is_superuser: false, permisos: SIN_PERMISOS,
    };
    renderizar();

    const boton = screen.getByRole("button", { name: /Ana/ });
    expect(screen.queryByText("Equipo")).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Administración" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Mis talleres" })).not.toBeInTheDocument();

    fireEvent.click(boton);
    expect(screen.getByText("ana@example.com")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Mis talleres" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Mis inscripciones" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Salir" }));
    expect(sesion.logout).toHaveBeenCalled();
  });

  it("test_should_use_the_email_when_the_account_has_no_name", () => {
    sesion.usuario = { email: "sin.nombre@example.com", first_name: "", permisos: SIN_PERMISOS };
    renderizar();
    expect(screen.getByRole("button", { name: /sin\.nombre/ })).toBeInTheDocument();
  });

  it("test_should_put_every_panel_section_in_the_admin_bar_and_mark_the_superuser", () => {
    sesion.usuario = {
      email: "admin@example.com",
      first_name: "Marisa",
      is_staff: true,
      is_superuser: true,
      permisos: {
        puede_ver_inscripciones: true,
        puede_editar_pagina: true,
        puede_gestionar_campus: true,
        puede_gestionar_talleres: true,
        puede_gestionar_oferta: true,
      },
    };
    renderizar();

    const admin = within(screen.getByRole("navigation", { name: "Administración" }));
    for (const texto of ["Inscripciones", "Pedidos de talleres", "Clases y material", "Página principal", "Configuración"]) {
      expect(admin.getByRole("link", { name: texto })).toBeInTheDocument();
    }
    // "Editar talleres" se alcanza desde Pedidos de talleres.
    expect(admin.queryByRole("link", { name: "Editar talleres" })).not.toBeInTheDocument();

    const sitio = within(screen.getByRole("navigation", { name: "Sitio" }));
    expect(sitio.queryByRole("link", { name: "Configuración" })).not.toBeInTheDocument();
    expect(sitio.getByText("Superusuario")).toBeInTheDocument();
  });

  it("test_should_show_only_the_sections_the_team_member_has_permission_for", () => {
    sesion.usuario = {
      email: "profe@example.com",
      first_name: "Profe",
      is_staff: false,
      is_superuser: false,
      permisos: { ...SIN_PERMISOS, puede_gestionar_talleres: true },
    };
    renderizar();

    const admin = within(screen.getByRole("navigation", { name: "Administración" }));
    expect(admin.getAllByRole("link").map((l) => l.textContent)).toEqual(["Editar talleres"]);
    expect(screen.getByText("Equipo")).toBeInTheDocument();
  });
});
