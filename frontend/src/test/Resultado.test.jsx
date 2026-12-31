import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import Resultado from "../pages/Resultado";
import { inscripcion, usuario } from "./datos";

vi.mock("../utils/navegacion", () => ({ navegarAfuera: vi.fn() }));
vi.mock("../api/inscripciones", () => ({ inscripcionesApi: { detalle: vi.fn(), reintentarPago: vi.fn() } }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ usuario: usuario(), cargando: false, logout: vi.fn() }) }));

import { inscripcionesApi } from "../api/inscripciones";
import { navegarAfuera } from "../utils/navegacion";

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/inscripciones/33/resultado"]}>
      <Routes>
        <Route path="/inscripciones/:id/resultado" element={<Resultado />} />
      </Routes>
    </MemoryRouter>
  );
}

const PAGO_MATRICULA = { id: 1, concepto: "matricula", concepto_display: "Matrícula", numero_cuota: null, monto: "90000.00", moneda: "ARS", vencimiento: null, estado: "aprobado", estado_display: "Aprobado", mp_payment_id: "555" };
const CUOTA_1 = { id: 2, concepto: "cuota", concepto_display: "Cuota", numero_cuota: 1, monto: "100000.00", moneda: "ARS", vencimiento: "2027-04-10", estado: "pendiente", estado_display: "Pendiente", mp_payment_id: null };

// Con link de Mercado Pago: pudo haber pagado.
const EN_PAGO = inscripcion({ checkout_url: "https://mp.test/pref-1" });

describe("Resultado", () => {
  beforeEach(() => vi.clearAllMocks());
  afterEach(() => vi.useRealTimers());

  it("test_should_show_confirmation_with_paid_amount_and_next_installment", async () => {
    inscripcionesApi.detalle.mockResolvedValue({ data: inscripcion({ estado: "confirmada", pagos: [PAGO_MATRICULA, CUOTA_1] }) });
    renderizar();

    expect(await screen.findByText("¡Ya tenés tu lugar!")).toBeInTheDocument();
    expect(screen.getByText("ARS 90.000 (matrícula)")).toBeInTheDocument();
    expect(screen.getByText("10/04/2027 · ARS 100.000")).toBeInTheDocument();
    expect(screen.getByText("555")).toBeInTheDocument();
  });

  it("test_should_poll_until_the_webhook_confirms_the_payment", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    inscripcionesApi.detalle
      .mockResolvedValueOnce({ data: EN_PAGO })
      .mockResolvedValue({ data: inscripcion({ estado: "confirmada", pagos: [PAGO_MATRICULA] }) });
    renderizar();

    expect(await screen.findByText("Estamos confirmando tu pago…")).toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });
    expect(await screen.findByText("¡Ya tenés tu lugar!")).toBeInTheDocument();
    expect(inscripcionesApi.detalle).toHaveBeenCalledTimes(2);
  });

  it("test_should_offer_to_retry_when_the_payment_was_rejected", async () => {
    const user = userEvent.setup();
    inscripcionesApi.detalle.mockResolvedValue({
      data: inscripcion({ pagos: [{ ...PAGO_MATRICULA, estado: "rechazado", estado_display: "Rechazado" }] }),
    });
    inscripcionesApi.reintentarPago.mockResolvedValue({ data: inscripcion({ checkout_url: "https://mp.test/pref-2" }) });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Intentar de nuevo" }));

    expect(inscripcionesApi.reintentarPago).toHaveBeenCalledWith("33");
    expect(navegarAfuera).toHaveBeenCalledWith("https://mp.test/pref-2");
  });

  it("test_should_keep_showing_the_enrollment_and_keep_polling_after_a_network_error", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    inscripcionesApi.detalle
      .mockResolvedValueOnce({ data: EN_PAGO })
      .mockRejectedValueOnce(new Error("sin red"))
      .mockResolvedValue({ data: inscripcion({ estado: "confirmada", pagos: [PAGO_MATRICULA] }) });
    renderizar();

    expect(await screen.findByText("Estamos confirmando tu pago…")).toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });
    expect(screen.queryByText(/No encontramos/)).not.toBeInTheDocument();
    await act(async () => {
      await vi.advanceTimersByTimeAsync(3000);
    });
    expect(await screen.findByText("¡Ya tenés tu lugar!")).toBeInTheDocument();
  });

  it("test_should_warn_not_to_pay_twice_when_confirmation_takes_too_long", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    inscripcionesApi.detalle.mockResolvedValue({ data: EN_PAGO });
    renderizar();

    await screen.findByText("Estamos confirmando tu pago…");
    await act(async () => {
      await vi.advanceTimersByTimeAsync(61000);
    });

    expect(await screen.findByText("Todavía no recibimos la confirmación")).toBeInTheDocument();
    expect(screen.getByText(/Si ya pagaste, no vuelvas a pagar/)).toBeInTheDocument();
  });

  it("test_should_not_say_it_is_confirming_when_there_was_no_payment_link", async () => {
    inscripcionesApi.detalle.mockResolvedValue({ data: inscripcion() });
    renderizar();

    expect(await screen.findByText("Falta pagar tu inscripción")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Intentar de nuevo" })).toBeInTheDocument();
    expect(screen.queryByText("Estamos confirmando tu pago…")).not.toBeInTheDocument();
  });

  it("test_should_explain_when_the_student_is_on_the_waiting_list", async () => {
    inscripcionesApi.detalle.mockResolvedValue({ data: inscripcion({ estado: "lista_espera", reserva_vence_en: null }) });
    renderizar();

    expect(await screen.findByText("Quedaste en lista de espera")).toBeInTheDocument();
  });
});
