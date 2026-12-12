import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import Landing from "../pages/Landing";
import { EDICION } from "./datos";

vi.mock("../api/publico", () => ({ publicoApi: { edicion: vi.fn() } }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ usuario: null, logout: vi.fn() }) }));

import { publicoApi } from "../api/publico";

function renderizar() {
  return render(
    <MemoryRouter>
      <Landing />
    </MemoryRouter>
  );
}

describe("Landing", () => {
  it("test_should_show_plans_from_the_api_and_link_to_enrollment", async () => {
    publicoApi.edicion.mockResolvedValue({ data: EDICION });
    renderizar();

    expect(await screen.findByText("ARS 670.000")).toBeInTheDocument();
    expect(screen.getByText("6 × ARS 100.000")).toBeInTheDocument();
    const botones = screen.getAllByRole("link", { name: "Inscribirme" });
    expect(botones[0]).toHaveAttribute("href", "/inscripcion/diplomatura-2027");
  });

  it("test_should_hide_enrollment_buttons_when_enrollment_is_closed", async () => {
    publicoApi.edicion.mockResolvedValue({ data: { ...EDICION, inscripcion_abierta: false } });
    renderizar();

    expect((await screen.findAllByText("La inscripción todavía no está abierta")).length).toBeGreaterThan(0);
    expect(screen.queryByRole("link", { name: "Inscribirme" })).not.toBeInTheDocument();
  });
});
