import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import PiePagina from "../components/PiePagina";
import Arrepentimiento from "../pages/Arrepentimiento";
import Privacidad from "../pages/Privacidad";
import Terminos from "../pages/Terminos";

vi.mock("../api/publico", () => ({ arrepentimientoApi: { enviar: vi.fn() } }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ usuario: null, logout: vi.fn() }) }));

import { arrepentimientoApi } from "../api/publico";

const enRouter = (ui) => render(<MemoryRouter>{ui}</MemoryRouter>);

describe("Páginas legales", () => {
  it("test_should_link_the_withdrawal_button_from_the_footer", () => {
    enRouter(<PiePagina />);
    expect(screen.getByRole("link", { name: "Botón de arrepentimiento" })).toHaveAttribute("href", "/arrepentimiento");
    expect(screen.getByRole("link", { name: "Política de privacidad" })).toHaveAttribute("href", "/privacidad");
    expect(screen.getByRole("link", { name: "Términos de la inscripción" })).toHaveAttribute("href", "/terminos");
  });

  it("test_should_mark_legal_texts_as_drafts_until_reviewed", () => {
    enRouter(<Privacidad />);
    expect(screen.getByRole("note")).toHaveTextContent("Borrador pendiente de revisión legal");
    enRouter(<Terminos />);
    expect(screen.getAllByText(/10 días corridos/).length).toBeGreaterThan(0);
  });

  it("test_should_send_the_withdrawal_request_without_login_and_show_the_code", async () => {
    const user = userEvent.setup();
    arrepentimientoApi.enviar.mockResolvedValue({ data: { codigo: "ARR-2027-000004", fecha: "2027-01-10T14:00:00Z" } });
    enRouter(<Arrepentimiento />);

    await user.type(screen.getByLabelText("Nombre y apellido"), "Rosa Paz");
    await user.type(screen.getByLabelText("Email"), "rosa@ejemplo.com");
    await user.type(screen.getByLabelText("DNI o pasaporte"), "30111222");
    await user.type(screen.getByLabelText("¿Qué contrataste?"), "Diplomatura 2027");
    await user.click(screen.getByRole("button", { name: "Enviar pedido de arrepentimiento" }));

    expect(arrepentimientoApi.enviar).toHaveBeenCalledWith(
      expect.objectContaining({ escuela: "sapikuna", nombre: "Rosa Paz", email: "rosa@ejemplo.com", documento: "30111222" })
    );
    expect(await screen.findByTestId("codigo-arrepentimiento")).toHaveTextContent("ARR-2027-000004");
  });

  it("test_should_show_field_errors_from_the_api", async () => {
    const user = userEvent.setup();
    arrepentimientoApi.enviar.mockRejectedValue({
      response: { data: { code: "invalido", detail: "Datos inválidos.", errors: { email: ["Ingresá un email válido."] } } },
    });
    enRouter(<Arrepentimiento />);

    await user.click(screen.getByRole("button", { name: "Enviar pedido de arrepentimiento" }));

    expect((await screen.findAllByText("Ingresá un email válido.")).length).toBeGreaterThan(0);
  });
});
