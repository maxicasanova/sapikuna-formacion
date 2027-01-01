import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import Campana from "../components/Campana";
import { notificacionesApi } from "../api/notificaciones";

const AVISO = { id: 12, titulo: "Actividad nueva: Urdido", texto: "Hasta el 20/04", url: "/mi-formacion/7", created_at: "2027-04-10T12:00:00Z", leida_en: null };

function renderizar() {
  return render(<MemoryRouter><Campana /></MemoryRouter>);
}

describe("Campana", () => {
  beforeEach(() => vi.clearAllMocks());

  it("test_should_show_the_unread_count_and_mark_as_read_up_to_the_newest_when_opened", async () => {
    const user = userEvent.setup();
    notificacionesApi.ultimas.mockResolvedValue({ data: { sin_leer: 2, resultados: [AVISO, { ...AVISO, id: 9, titulo: "Vieja", leida_en: "2027-04-01T12:00:00Z" }] } });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "Avisos: 2 sin leer" }));

    await waitFor(() => expect(notificacionesApi.leer).toHaveBeenCalledWith(12));
    expect(screen.getByRole("link", { name: /Actividad nueva: Urdido/ })).toHaveAttribute("href", "/mi-formacion/7");
    expect(screen.getByText("(nuevo)")).toBeInTheDocument(); // sigue resaltada mientras está abierta
    expect(await screen.findByRole("button", { name: "Avisos" })).toBeInTheDocument();
  });

  it("test_should_not_mark_anything_when_there_is_nothing_unread", async () => {
    const user = userEvent.setup();
    notificacionesApi.ultimas.mockResolvedValue({ data: { sin_leer: 0, resultados: [] } });
    renderizar();
    await user.click(screen.getByRole("button", { name: "Avisos" }));
    expect(await screen.findByText("Todavía no tenés avisos.")).toBeVisible();
    expect(notificacionesApi.leer).not.toHaveBeenCalled();
  });

  it("test_should_stay_quiet_when_the_api_fails_until_it_is_opened", async () => {
    const user = userEvent.setup();
    notificacionesApi.ultimas.mockRejectedValue(new Error("sin red"));
    renderizar();
    await act(async () => {});
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Avisos" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("No pudimos cargar");
  });
});
