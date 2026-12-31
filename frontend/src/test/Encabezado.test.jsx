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
const TODOS = Object.fromEntries(Object.keys(SIN_PERMISOS).map((k) => [k, true]));

function renderizar(ruta = "/") {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <Encabezado />
    </MemoryRouter>
  );
}

function barraAdmin() {
  return within(screen.getByRole("navigation", { name: "Administración" }));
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

  it("test_should_show_the_name_and_keep_personal_links_in_the_menu_when_a_student_is_logged_in", () => {
    sesion.usuario = {
      email: "ana@example.com", first_name: "Ana", is_staff: false, is_superuser: false, permisos: SIN_PERMISOS,
    };
    renderizar();

    const boton = screen.getByRole("button", { name: /Ana/ });
    expect(screen.queryByText("Equipo")).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Administración" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Mis talleres" })).not.toBeInTheDocument();

    fireEvent.click(boton);
    expect(boton).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("ana@example.com")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Mis talleres" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Mis inscripciones" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Salir" }));
    expect(sesion.logout).toHaveBeenCalled();
  });

  it("test_should_close_the_menu_and_return_focus_when_escape_is_pressed", () => {
    sesion.usuario = { email: "ana@example.com", first_name: "Ana", permisos: SIN_PERMISOS };
    renderizar();
    const boton = screen.getByRole("button", { name: /Ana/ });
    fireEvent.click(boton);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(boton).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("link", { name: "Mis talleres" })).not.toBeInTheDocument();
    expect(boton).toHaveFocus();
  });

  it("test_should_close_the_menu_when_clicking_outside", () => {
    sesion.usuario = { email: "ana@example.com", first_name: "Ana", permisos: SIN_PERMISOS };
    renderizar();
    fireEvent.click(screen.getByRole("button", { name: /Ana/ }));
    fireEvent.mouseDown(document.body);
    expect(screen.queryByRole("link", { name: "Mis talleres" })).not.toBeInTheDocument();
  });

  it("test_should_use_the_email_when_the_account_has_no_name", () => {
    sesion.usuario = { email: "sin.nombre@example.com", first_name: "", permisos: SIN_PERMISOS };
    renderizar();
    expect(screen.getByRole("button", { name: /sin\.nombre/ })).toBeInTheDocument();
  });

  it("test_should_list_panel_sections_only_in_the_admin_bar_when_the_user_is_superuser", () => {
    sesion.usuario = {
      email: "admin@example.com", first_name: "Marisa", is_staff: true, is_superuser: true, permisos: TODOS,
    };
    renderizar();

    const admin = barraAdmin();
    for (const texto of ["Inscripciones", "Pedidos de talleres", "Clases y material", "Página principal", "Configuración"]) {
      expect(admin.getByRole("link", { name: texto })).toBeInTheDocument();
    }
    // "Editar talleres" se alcanza desde Pedidos de talleres.
    expect(admin.queryByRole("link", { name: "Editar talleres" })).not.toBeInTheDocument();

    const sitio = within(screen.getByRole("navigation", { name: "Sitio" }));
    expect(sitio.queryByRole("link", { name: "Configuración" })).not.toBeInTheDocument();
    expect(sitio.getByText("Superusuario")).toBeInTheDocument();
  });

  it("test_should_name_the_current_section_and_toggle_the_admin_menu_when_the_mobile_button_is_pressed", () => {
    sesion.usuario = { email: "admin@example.com", first_name: "Marisa", is_superuser: true, permisos: TODOS };
    renderizar("/panel/campus");

    const boton = barraAdmin().getByRole("button", { name: /Administración: Clases y material/ });
    const lista = document.getElementById(boton.getAttribute("aria-controls"));
    expect(boton).toHaveAttribute("aria-expanded", "false");
    expect(lista).toHaveClass("hidden", "sm:contents"); // en pantallas grandes, siempre a la vista

    fireEvent.click(boton);
    expect(boton).toHaveAttribute("aria-expanded", "true");
    expect(lista).not.toHaveClass("hidden");

    fireEvent.click(barraAdmin().getByRole("link", { name: "Configuración" }));
    expect(barraAdmin().getByRole("button", { name: /Administración: Configuración/ })).toHaveAttribute("aria-expanded", "false");
  });

  it("test_should_show_only_the_permitted_sections_when_a_team_member_has_one_permission", () => {
    sesion.usuario = {
      email: "profe@example.com", first_name: "Profe", is_staff: false, is_superuser: false,
      permisos: { ...SIN_PERMISOS, puede_gestionar_talleres: true },
    };
    renderizar();

    expect(barraAdmin().getAllByRole("link").map((l) => l.textContent)).toEqual(["Editar talleres"]);
    expect(screen.getByText("Equipo")).toBeInTheDocument();
  });

  it("test_should_mark_the_parent_section_as_current_when_on_a_page_reached_from_it", () => {
    sesion.usuario = { email: "admin@example.com", first_name: "Marisa", is_superuser: true, permisos: TODOS };
    renderizar("/panel/talleres");
    expect(barraAdmin().getByRole("link", { name: "Pedidos de talleres" })).toHaveAttribute("aria-current", "page");
    expect(barraAdmin().getByRole("link", { name: "Inscripciones" })).not.toHaveAttribute("aria-current");
  });

  it("test_should_show_the_same_site_sections_on_every_page", () => {
    for (const ruta of ["/", "/escuela", "/talleres/krokbragd"]) {
      const { unmount } = renderizar(ruta);
      const sitio = within(screen.getByRole("navigation", { name: "Sitio" }));
      expect(sitio.getAllByRole("link").map((l) => l.textContent)).toEqual([
        "Formación", "La escuela", "Talleres", "Iniciar sesión",
      ]);
      unmount();
    }
  });

  it.each([
    ["/", "Formación"],
    ["/inscripcion/formacion-2027", "Formación"],
    ["/escuela", "La escuela"],
    ["/talleres/packs/inicial", "Talleres"],
  ])("test_should_mark_the_current_site_section_when_on_%s", (ruta, actual) => {
    renderizar(ruta);
    const sitio = within(screen.getByRole("navigation", { name: "Sitio" }));
    const marcados = sitio.getAllByRole("link").filter((l) => l.getAttribute("aria-current") === "page");
    expect(marcados.map((l) => l.textContent)).toEqual([actual]);
  });

  it.each(["/mis-talleres", "/panel/talleres", "/panel/escuela", "/inscripciones/1/resultado", "/ingresar"])(
    "test_should_mark_no_site_section_when_on_%s",
    (ruta) => {
      renderizar(ruta);
      const sitio = within(screen.getByRole("navigation", { name: "Sitio" }));
      expect(sitio.getAllByRole("link").filter((l) => l.hasAttribute("aria-current"))).toEqual([]);
    }
  );

  it("test_should_mark_inscripciones_as_current_when_on_interesadas", () => {
    sesion.usuario = { email: "admin@example.com", first_name: "Marisa", is_superuser: true, permisos: TODOS };
    renderizar("/panel/interesadas");
    expect(barraAdmin().getByRole("link", { name: "Inscripciones" })).toHaveAttribute("aria-current", "page");
  });
});
