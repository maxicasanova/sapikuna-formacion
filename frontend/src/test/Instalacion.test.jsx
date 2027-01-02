import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { existsSync, readFileSync } from "fs";
import { join } from "path";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { vi } from "vitest";
import MenuCuenta from "../components/MenuCuenta";
import InicioApp from "../pages/InicioApp";
import { usuario } from "./datos";

const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

function avisarQueSeInstala() {
  const evento = new Event("beforeinstallprompt", { cancelable: true });
  evento.prompt = vi.fn(() => Promise.resolve({ outcome: "accepted" }));
  act(() => void window.dispatchEvent(evento));
  return evento;
}

describe("Instalar la app", () => {
  it("test_should_offer_the_install_only_when_the_browser_allows_it", async () => {
    const user = userEvent.setup();
    render(<MemoryRouter><MenuCuenta usuario={usuario({})} onSalir={vi.fn()} /></MemoryRouter>);
    await user.click(screen.getByRole("button", { name: /Cuenta de/ }));
    expect(screen.queryByRole("button", { name: "Instalar la app" })).not.toBeInTheDocument();

    const evento = avisarQueSeInstala();
    expect(evento.defaultPrevented).toBe(true);
    await user.click(screen.getByRole("button", { name: "Instalar la app" }));
    expect(evento.prompt).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(screen.queryByText("Instalar la app")).not.toBeInTheDocument());
  });

  it("test_should_hide_the_button_when_it_was_installed_from_the_browser_menu", () => {
    render(<MemoryRouter><MenuCuenta usuario={usuario({})} onSalir={vi.fn()} /></MemoryRouter>);
    avisarQueSeInstala();
    expect(screen.getByText("Instalar la app")).toBeInTheDocument();
    act(() => void window.dispatchEvent(new Event("appinstalled")));
    expect(screen.queryByText("Instalar la app")).not.toBeInTheDocument();
  });

  it("test_should_not_break_when_the_browser_rejects_the_install", async () => {
    const user = userEvent.setup();
    render(<MemoryRouter><MenuCuenta usuario={usuario({})} onSalir={vi.fn()} /></MemoryRouter>);
    const evento = avisarQueSeInstala();
    evento.prompt.mockRejectedValue(new Error("rechazado"));
    await user.click(screen.getByRole("button", { name: /Cuenta de/ }));
    await user.click(screen.getByRole("button", { name: "Instalar la app" }));
    expect(evento.prompt).toHaveBeenCalled();
  });

  it("test_should_have_every_icon_the_manifest_names", () => {
    const publico = join(process.cwd(), "public");
    const manifiesto = JSON.parse(readFileSync(join(publico, "manifest.json"), "utf8"));
    expect(manifiesto.start_url).toBe("/app");
    for (const { src } of manifiesto.icons) expect(existsSync(join(publico, src))).toBe(true);
  });
});

describe("InicioApp", () => {
  function Donde() {
    const { pathname, search } = useLocation();
    return <p>{pathname}{search}</p>;
  }
  const abrir = (quien, cargando = false) => {
    auth.valor = { usuario: quien, cargando };
    render(<MemoryRouter initialEntries={["/app"]}><Routes><Route path="/app" element={<InicioApp />} /><Route path="*" element={<Donde />} /></Routes></MemoryRouter>);
  };

  it("test_should_ask_to_log_in_and_come_back_when_there_is_no_session", () => {
    abrir(null);
    expect(screen.getByText("/ingresar?siguiente=/app")).toBeInTheDocument();
  });
  it("test_should_wait_instead_of_asking_to_log_in_while_the_session_loads", () => {
    abrir(null, true);
    expect(screen.getByText("Cargando…")).toBeInTheDocument();
  });
  it("test_should_open_the_first_permitted_section_for_the_team", () => {
    abrir(usuario({ puede_gestionar_campus: true }));
    expect(screen.getByText("/panel/campus")).toBeInTheDocument();
  });
  it("test_should_open_the_enrollments_for_a_student", () => {
    abrir(usuario({}));
    expect(screen.getByText("/mis-inscripciones")).toBeInTheDocument();
  });
});
