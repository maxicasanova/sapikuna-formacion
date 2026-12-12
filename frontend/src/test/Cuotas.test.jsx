import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import MisInscripciones from "../pages/MisInscripciones";
import { inscripcion, usuario } from "./datos";

vi.mock("../utils/navegacion", () => ({ navegarAfuera: vi.fn() }));
vi.mock("../api/pagos", () => ({ pagosApi: { pagarCuota: vi.fn() } }));
vi.mock("../api/inscripciones", () => ({ inscripcionesApi: { mias: vi.fn() } }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { inscripcionesApi } from "../api/inscripciones";
import { pagosApi } from "../api/pagos";
import { navegarAfuera } from "../utils/navegacion";

const MATRICULA = { id: 1, concepto: "matricula", concepto_display: "Matrícula", numero_cuota: null, monto: "90000.00", moneda: "ARS", vencimiento: null, estado: "aprobado", estado_display: "Aprobado" };
const CUOTA_VENCIDA = { id: 2, concepto: "cuota", concepto_display: "Cuota", numero_cuota: 1, monto: "100000.00", moneda: "ARS", vencimiento: "2020-04-10", estado: "pendiente", estado_display: "Pendiente" };
const CUOTA_FUTURA = { id: 3, concepto: "cuota", concepto_display: "Cuota", numero_cuota: 2, monto: "100000.00", moneda: "ARS", vencimiento: "2099-05-10", estado: "pendiente", estado_display: "Pendiente" };
const CUOTA_PAGA = { ...CUOTA_FUTURA, id: 4, numero_cuota: 3, estado: "aprobado", estado_display: "Aprobado" };

function renderizar(url = "/mis-inscripciones") {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <MisInscripciones />
    </MemoryRouter>
  );
}

describe("Cuotas en Mis inscripciones", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: usuario(), cargando: false, logout: vi.fn() };
  });

  it("test_should_offer_to_pay_unpaid_installments_and_mark_overdue_ones", async () => {
    inscripcionesApi.mias.mockResolvedValue({
      data: [inscripcion({ estado: "confirmada", estado_display: "Confirmada", pagos: [MATRICULA, CUOTA_VENCIDA, CUOTA_FUTURA, CUOTA_PAGA] })],
    });
    renderizar();

    expect(await screen.findAllByRole("button", { name: "Pagar" })).toHaveLength(2);
    expect(screen.getByText("Vencida")).toBeInTheDocument();
  });

  it("test_should_go_to_mercadopago_with_only_the_installment_id", async () => {
    const user = userEvent.setup();
    inscripcionesApi.mias.mockResolvedValue({ data: [inscripcion({ estado: "confirmada", pagos: [CUOTA_FUTURA] })] });
    pagosApi.pagarCuota.mockResolvedValue({ data: { checkout_url: "https://mp.test/c2" } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Pagar" }));

    expect(pagosApi.pagarCuota).toHaveBeenCalledWith(3);
    expect(navegarAfuera).toHaveBeenCalledWith("https://mp.test/c2");
  });

  it("test_should_not_offer_to_pay_when_the_enrollment_is_not_confirmed", async () => {
    inscripcionesApi.mias.mockResolvedValue({ data: [inscripcion({ estado: "cancelada", pagos: [CUOTA_FUTURA] })] });
    renderizar();

    await screen.findByText(/Cuota 2/);
    expect(screen.queryByRole("button", { name: "Pagar" })).not.toBeInTheDocument();
  });

  it("test_should_show_the_api_error_when_the_link_cannot_be_created", async () => {
    const user = userEvent.setup();
    inscripcionesApi.mias.mockResolvedValue({ data: [inscripcion({ estado: "confirmada", pagos: [CUOTA_FUTURA] })] });
    pagosApi.pagarCuota.mockRejectedValue({ response: { data: { code: "mercadopago_no_disponible", detail: "No pudimos generar el link de pago." } } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Pagar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("No pudimos generar el link de pago.");
    expect(navegarAfuera).not.toHaveBeenCalled();
  });

  it("test_should_say_not_to_pay_twice_when_coming_back_from_mercadopago", async () => {
    inscripcionesApi.mias.mockResolvedValue({ data: [] });
    renderizar("/mis-inscripciones?pago=3");
    expect(await screen.findByRole("status")).toHaveTextContent("No hace falta pagar de nuevo");
  });
});
