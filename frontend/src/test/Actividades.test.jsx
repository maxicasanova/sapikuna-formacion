import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Link, MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import ActividadesAlumna from "../components/actividades/ActividadesAlumna";
import RutaConPermiso from "../components/RutaConPermiso";
import PanelActividades from "../pages/PanelActividades";
import PanelEntregas from "../pages/PanelEntregas";
import { usuario } from "./datos";

vi.mock("../api/actividades", () => ({
  LIMITE_ENTREGA: 15 * 1024 * 1024,
  MAXIMO_ARCHIVOS: 10,
  actividadesApi: { deCohorte: vi.fn(), subirArchivo: vi.fn(), entregar: vi.fn() },
  actividadesEscuelaApi: { listar: vi.fn(), crear: vi.fn(), actualizar: vi.fn(), borrar: vi.fn(), entregas: vi.fn(), corregir: vi.fn() },
}));
vi.mock("../api/campus", () => ({ campusEscuelaApi: { ediciones: vi.fn(), modulos: vi.fn() } }));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { actividadesApi, actividadesEscuelaApi } from "../api/actividades";
import { campusEscuelaApi } from "../api/campus";

const FOTO = { id: "f1", nombre: "telar.jpg", content_type: "image/jpeg", tamanio_bytes: 1000, url: "/api/v1/actividades/archivos/f1/" };
const ACTIVIDAD = { id: 3, titulo: "Primer urdido", consigna: "Urdí un bastidor.", modulo: "Módulo 1", fecha_limite: null, entrega: null };
const ENTREGA = {
  estado: "entregada", estado_display: "Entregada", comentario: "Me costó", entregada_en: "2027-04-19T15:00:00Z",
  fuera_de_termino: false, devolucion: "", corregida_en: null, archivos: [FOTO],
};

function alumna(actividad) {
  actividadesApi.deCohorte.mockResolvedValue({ data: actividad ? [actividad] : [] });
  return render(<MemoryRouter><ActividadesAlumna edicionId="7" /></MemoryRouter>);
}

beforeEach(() => {
  vi.clearAllMocks();
  auth.valor = { usuario: usuario({ puede_gestionar_campus: true }), cargando: false, logout: vi.fn() };
});

describe("Actividades de la alumna", () => {
  it("test_should_not_show_the_section_when_there_are_no_activities", async () => {
    const { container } = alumna(null);
    await waitFor(() => expect(container).toBeEmptyDOMElement());
  });

  it("test_should_upload_photos_and_submit_their_ids", async () => {
    const user = userEvent.setup();
    actividadesApi.subirArchivo.mockResolvedValue({ data: FOTO });
    actividadesApi.entregar.mockResolvedValue({ data: ENTREGA });
    alumna(ACTIVIDAD);

    await user.click(await screen.findByRole("button", { name: "Entregar" }));
    expect(screen.getByRole("button", { name: "Entregar" })).toBeDisabled(); // vacía
    await user.upload(screen.getByLabelText("Fotos o PDF"), new File(["x"], "telar.jpg", { type: "image/jpeg" }));
    expect(await screen.findByRole("button", { name: "Ver telar.jpg" })).toBeInTheDocument();
    await user.type(screen.getByLabelText("Comentario (opcional)"), "Me costó");
    await user.click(screen.getByRole("button", { name: "Entregar" }));

    expect(actividadesApi.entregar).toHaveBeenCalledWith(3, { comentario: "Me costó", archivos: ["f1"] });
    expect(await screen.findByRole("status")).toHaveTextContent("La escuela ya la puede ver");
    expect(screen.getByText("Entregada")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Cambiar mi entrega" })).toBeInTheDocument();
  });

  it("test_should_keep_the_good_files_and_name_the_failed_one_when_an_upload_fails", async () => {
    const user = userEvent.setup();
    actividadesApi.subirArchivo.mockRejectedValueOnce({ response: { data: { detail: "Formato no permitido." } } }).mockResolvedValueOnce({ data: FOTO });
    alumna(ACTIVIDAD);
    await user.click(await screen.findByRole("button", { name: "Entregar" }));
    fireEvent.change(screen.getByLabelText("Fotos o PDF"), {
      target: { files: [new File(["x"], "raro.png", { type: "image/png" }), new File(["x"], "telar.jpg", { type: "image/jpeg" })] },
    });
    expect(await screen.findByText("raro.png: Formato no permitido.")).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Ver telar.jpg" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Entregar" })).toBeEnabled();
  });

  it("test_should_show_the_feedback_and_offer_to_submit_again_when_it_has_to_be_redone", async () => {
    alumna({ ...ACTIVIDAD, entrega: { ...ENTREGA, estado: "rehacer", estado_display: "Para rehacer", devolucion: "Más tensión.", fuera_de_termino: true } });
    expect(await screen.findByText("Más tensión.")).toBeInTheDocument();
    expect(screen.getByText("Fuera de término")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Volver a entregar" })).toBeInTheDocument();
  });

  it("test_should_not_offer_changes_when_it_is_approved", async () => {
    alumna({ ...ACTIVIDAD, entrega: { ...ENTREGA, estado: "aprobada", estado_display: "Aprobada" } });
    expect(await screen.findByText("Aprobada")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /entrega/i })).not.toBeInTheDocument();
  });

  it("test_should_still_allow_submitting_when_the_deadline_passed", async () => {
    alumna({ ...ACTIVIDAD, fecha_limite: "2020-01-01" });
    expect(await screen.findByText(/queda marcada como fuera de término/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Entregar" })).toBeEnabled();
  });

  it("test_should_open_and_close_a_photo_with_the_keyboard", async () => {
    const user = userEvent.setup();
    alumna({ ...ACTIVIDAD, entrega: ENTREGA });
    const miniatura = await screen.findByRole("button", { name: "Ver telar.jpg" });
    await user.click(miniatura);
    expect(screen.getByRole("dialog", { name: "telar.jpg" })).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(miniatura).toHaveFocus();
  });
});

const FILA = { id: 3, modulo: 1, modulo_titulo: "Módulo 1", titulo: "Primer urdido", consigna: "Urdí.", fecha_limite: "2027-04-20", publicada: true, orden: 0, total_entregas: 2, por_corregir: 1 };
const DE_PANEL = { ...ENTREGA, id: 50, alumna: { id: 9, nombre: "Rosario Ibarra", email: "rosario@ejemplo.com" } };

function panel(ruta) {
  return render(
    <MemoryRouter initialEntries={[ruta]}>
      <Routes>
        <Route path="/panel/actividades" element={<RutaConPermiso permiso="puede_gestionar_campus"><PanelActividades /></RutaConPermiso>} />
        <Route path="/panel/actividades/:actividadId" element={<RutaConPermiso permiso="puede_gestionar_campus"><PanelEntregas /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Actividades en el panel", () => {
  beforeEach(() => {
    campusEscuelaApi.ediciones.mockResolvedValue({ data: [{ id: 7, nombre: "2027", curso: "Formación", fecha_inicio: "2027-04-05", fecha_fin: "2099-12-01" }] });
    campusEscuelaApi.modulos.mockResolvedValue({ data: [{ id: 1, titulo: "Módulo 1" }] });
    actividadesEscuelaApi.listar.mockResolvedValue({ data: [FILA] });
    actividadesEscuelaApi.entregas.mockResolvedValue({ data: { actividad: FILA, entregas: [DE_PANEL], faltan: [{ id: 10, nombre: "Lucía Paz", email: "lucia@ejemplo.com" }] } });
  });

  it("test_should_not_exist_without_the_campus_permission", () => {
    auth.valor = { usuario: usuario({ puede_editar_pagina: true }), cargando: false, logout: vi.fn() };
    panel("/panel/actividades");
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_create_an_activity_without_a_deadline", async () => {
    const user = userEvent.setup();
    actividadesEscuelaApi.crear.mockResolvedValue({ data: FILA });
    panel("/panel/actividades");
    expect(await screen.findByText("1 por corregir")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "+ Nueva actividad" }));
    const form = within(screen.getByTestId("form-actividad"));
    await user.type(form.getByLabelText("Título"), "Tapiz");
    await user.type(form.getByLabelText("Consigna"), "Tejé un tapiz.");
    await user.click(form.getByRole("button", { name: "Crear actividad" }));

    expect(actividadesEscuelaApi.crear).toHaveBeenCalledWith({ modulo: 1, titulo: "Tapiz", consigna: "Tejé un tapiz.", fecha_limite: null, publicada: true });
    await waitFor(() => expect(screen.queryByTestId("form-actividad")).not.toBeInTheDocument());
  });

  it("test_should_require_feedback_to_redo_and_send_the_version_on_screen", async () => {
    const user = userEvent.setup();
    actividadesEscuelaApi.corregir.mockResolvedValue({ data: { ...DE_PANEL, estado: "rehacer", estado_display: "Para rehacer", devolucion: "Más tensión", corregida_en: "2027-04-20T10:00:00Z" } });
    panel("/panel/actividades/3");

    await user.click(await screen.findByRole("button", { name: "Pedir que la rehaga" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Contale qué tiene que rehacer.");
    expect(actividadesEscuelaApi.corregir).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText("Devolución"), "Más tensión");
    await user.click(screen.getByRole("button", { name: "Pedir que la rehaga" }));
    expect(actividadesEscuelaApi.corregir).toHaveBeenCalledWith(50, { estado: "rehacer", devolucion: "Más tensión", version: ENTREGA.entregada_en });
    expect(await screen.findByRole("status")).toHaveTextContent("Listo: le avisamos a Rosario Ibarra.");
    expect(screen.getByRole("button", { name: "Corregidas (1)" })).toBeInTheDocument();
  });

  it("test_should_reload_when_the_student_submitted_again_meanwhile", async () => {
    const user = userEvent.setup();
    actividadesEscuelaApi.corregir.mockRejectedValue({ response: { status: 409, data: { code: "entrega_cambio", detail: "La alumna volvió a entregar mientras la corregías." } } });
    panel("/panel/actividades/3");
    await user.click(await screen.findByRole("button", { name: "Aprobar" }));
    expect(await screen.findByRole("status")).toHaveTextContent("volvió a entregar");
    await waitFor(() => expect(actividadesEscuelaApi.entregas).toHaveBeenCalledTimes(2));
  });

  it("test_should_keep_the_typed_feedback_when_switching_filters_or_after_a_conflict", async () => {
    const user = userEvent.setup();
    panel("/panel/actividades/3");
    await user.type(await screen.findByLabelText("Devolución"), "Un texto largo");
    await user.click(screen.getByRole("button", { name: "Corregidas (0)" }));
    await user.click(screen.getByRole("button", { name: "Por corregir (1)" }));
    expect(screen.getByLabelText("Devolución")).toHaveValue("Un texto largo");

    actividadesEscuelaApi.corregir.mockRejectedValue({ response: { status: 409, data: { code: "entrega_cambio", detail: "Volvió a entregar." } } });
    actividadesEscuelaApi.entregas.mockResolvedValue({ data: { actividad: FILA, entregas: [{ ...DE_PANEL, comentario: "v2", entregada_en: "2027-04-21T15:00:00Z" }], faltan: [] } });
    await user.click(screen.getByRole("button", { name: "Aprobar" }));
    expect(await screen.findByText("v2")).toBeInTheDocument();
    expect(screen.getByLabelText("Devolución")).toHaveValue("Un texto largo");
  });

  it("test_should_ignore_a_late_response_when_another_activity_was_opened", async () => {
    const user = userEvent.setup();
    let responderTarde;
    actividadesEscuelaApi.entregas.mockImplementation((id) =>
      id === "3"
        ? new Promise((resolver) => (responderTarde = () => resolver({ data: { actividad: FILA, entregas: [DE_PANEL], faltan: [] } })))
        : Promise.resolve({ data: { actividad: { ...FILA, id: 4, titulo: "Tapiz" }, entregas: [], faltan: [] } })
    );
    render(
      <MemoryRouter initialEntries={["/panel/actividades/3"]}>
        <Link to="/panel/actividades/4">otra</Link>
        <Routes><Route path="/panel/actividades/:actividadId" element={<PanelEntregas />} /></Routes>
      </MemoryRouter>
    );
    await user.click(screen.getByRole("link", { name: "otra" }));
    expect(await screen.findByRole("heading", { name: "Tapiz" })).toBeInTheDocument();
    await act(async () => responderTarde());
    expect(screen.getByRole("heading", { name: "Tapiz" })).toBeInTheDocument();
    expect(screen.queryByText("Rosario Ibarra")).not.toBeInTheDocument();
  });

  it("test_should_reload_when_a_link_to_the_same_page_is_pressed", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/panel/actividades/3"]}>
        <Link to="/panel/actividades/3">aviso</Link>
        <Routes><Route path="/panel/actividades/:actividadId" element={<PanelEntregas />} /></Routes>
      </MemoryRouter>
    );
    await screen.findByText("Rosario Ibarra");
    await user.click(screen.getByRole("link", { name: "aviso" }));
    await waitFor(() => expect(actividadesEscuelaApi.entregas).toHaveBeenCalledTimes(2));
  });

  it("test_should_list_who_has_not_submitted", async () => {
    const user = userEvent.setup();
    panel("/panel/actividades/3");
    await user.click(await screen.findByRole("button", { name: "Sin entregar (1)" }));
    expect(screen.getByText("Lucía Paz")).toBeInTheDocument();
  });
});
