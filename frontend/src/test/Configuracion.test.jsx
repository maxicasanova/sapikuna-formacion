import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import RutaConPermiso from "../components/RutaConPermiso";
import Configuracion from "../pages/Configuracion";
import { usuario } from "./datos";

vi.mock("../api/oferta", () => ({
  ofertaApi: {
    cursos: vi.fn(), crearCurso: vi.fn(), actualizarCurso: vi.fn(), ediciones: vi.fn(), crearEdicion: vi.fn(),
    actualizarEdicion: vi.fn(), planes: vi.fn(), crearPlan: vi.fn(), actualizarPlan: vi.fn(),
  },
}));
const auth = vi.hoisted(() => ({ valor: null }));
vi.mock("../api/interesadas", () => ({
  escuelaApi: {
    datos: vi.fn(() => Promise.resolve({ data: { email_contacto: "hola@sapikuna.com", whatsapp: "" } })),
    actualizarDatos: vi.fn((datos) => Promise.resolve({ data: datos })),
  },
}));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth.valor }));

import { ofertaApi } from "../api/oferta";

const CURSO = { id: 1, nombre: "Diplomatura en Telar", slug: "diplomatura", bajada: "", descripcion: "", modalidad: "hibrida", publicado: true };
const EDICION = {
  id: 7, curso: 1, nombre: "Cohorte abril 2027", slug: "diplomatura-2027", fecha_inicio: "2027-04-05", fecha_fin: "2027-09-17",
  cupo: null, inscripcion_abierta: false, cierre_inscripcion: null, lugar_presencial: "", minutos_reserva_pago: 60,
  horas_reserva_lugar_ofrecido: 48, lugares_ocupados: 3, tiene_inscripciones: true,
};
const PLAN_LIBRE = { id: 11, edicion: 7, nombre: "Pago único", descripcion: "", moneda: "ARS", tipo: "unico", monto_matricula: null, monto_cuota: "1.00", cantidad_cuotas: 1, fecha_primera_cuota: null, dia_vencimiento: 10, activo: true, orden: 1, total: "1.00", tiene_inscripciones: false };
const PLAN_USADO = { ...PLAN_LIBRE, id: 12, nombre: "Desde el exterior", moneda: "USD", monto_cuota: "500.00", tiene_inscripciones: true };

afterEach(() => {
  delete document.documentElement.dataset.tema;
  localStorage.clear();
});

function renderizar() {
  return render(
    <MemoryRouter initialEntries={["/panel/configuracion"]}>
      <Routes>
        <Route path="/panel/configuracion" element={<RutaConPermiso permiso="puede_gestionar_oferta"><Configuracion /></RutaConPermiso>} />
        <Route path="/" element={<p>inicio</p>} />
      </Routes>
    </MemoryRouter>
  );
}

describe("Configuración", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    auth.valor = { usuario: usuario({ puede_gestionar_oferta: true }), cargando: false, logout: vi.fn() };
    ofertaApi.cursos.mockResolvedValue({ data: [CURSO] });
    ofertaApi.ediciones.mockResolvedValue({ data: [EDICION] });
    ofertaApi.planes.mockResolvedValue({ data: [PLAN_LIBRE, PLAN_USADO] });
  });

  it("test_should_not_exist_without_the_offer_permission", () => {
    auth.valor = { usuario: usuario({ puede_ver_inscripciones: true }), cargando: false, logout: vi.fn() };
    renderizar();
    expect(screen.getByText("inicio")).toBeInTheDocument();
  });

  it("test_should_open_enrollment_and_remove_the_quota_limit", async () => {
    const user = userEvent.setup();
    ofertaApi.actualizarEdicion.mockResolvedValue({ data: { ...EDICION, inscripcion_abierta: true } });
    renderizar();

    await user.click(await screen.findByLabelText("Inscripción abierta"));
    const cohorte = screen.getByRole("heading", { name: "Cohorte" }).closest("section");
    await user.click(within(cohorte).getByRole("button", { name: "Guardar cambios" }));

    expect(ofertaApi.actualizarEdicion).toHaveBeenCalledWith(7, expect.objectContaining({ inscripcion_abierta: true, cupo: null }));
    expect(await within(cohorte).findByRole("status")).toHaveTextContent("Guardado");
  });

  it("test_should_change_the_price_of_a_plan_without_enrollments", async () => {
    const user = userEvent.setup();
    ofertaApi.actualizarPlan.mockResolvedValue({ data: { ...PLAN_LIBRE, monto_cuota: "670000.00" } });
    renderizar();

    const fila = (await screen.findByText("Pago único")).closest("li");
    await user.click(within(fila).getByRole("button", { name: "Editar" }));
    const formulario = screen.getByTestId("form-plan");
    const precio = within(formulario).getByLabelText("Precio");
    await user.clear(precio);
    await user.type(precio, "670000");
    await user.click(within(formulario).getByRole("button", { name: "Guardar cambios" }));

    expect(ofertaApi.actualizarPlan).toHaveBeenCalledWith(11, expect.objectContaining({ monto_cuota: "670000" }));
  });

  it("test_should_lock_prices_of_a_plan_with_enrollments_and_offer_a_new_one", async () => {
    const user = userEvent.setup();
    ofertaApi.actualizarPlan.mockResolvedValue({ data: { ...PLAN_USADO, activo: false } });
    ofertaApi.crearPlan.mockResolvedValue({ data: { ...PLAN_USADO, id: 13 } });
    renderizar();

    const fila = (await screen.findByText("Desde el exterior")).closest("li");
    await user.click(within(fila).getByRole("button", { name: "Editar" }));
    let formulario = screen.getByTestId("form-plan");
    expect(within(formulario).getByLabelText("Precio")).toBeDisabled();

    // Guardar un plan bloqueado nunca manda precio ni cuotas.
    await user.click(within(formulario).getByLabelText("Activo (se ofrece al inscribirse)"));
    await user.click(within(formulario).getByRole("button", { name: "Guardar cambios" }));
    const enviado = ofertaApi.actualizarPlan.mock.calls[0][1];
    expect(enviado.activo).toBe(false);
    expect(enviado).not.toHaveProperty("monto_cuota");

    const filaDeNuevo = (await screen.findByText("Desde el exterior")).closest("li");
    await user.click(within(filaDeNuevo).getByRole("button", { name: "Editar" }));
    await user.click(screen.getByRole("button", { name: "Crear uno nuevo a partir de este" }));
    formulario = screen.getByTestId("form-plan");
    expect(within(formulario).getByLabelText("Precio")).not.toBeDisabled();
    await user.click(within(formulario).getByRole("button", { name: "Crear plan" }));

    expect(ofertaApi.crearPlan).toHaveBeenCalledWith(
      expect.objectContaining({ nombre: "Desde el exterior (nuevo)", moneda: "USD", monto_cuota: "500.00", edicion: 7, activo: true })
    );
    // Y desactiva el anterior (casilla marcada por defecto).
    expect(ofertaApi.actualizarPlan).toHaveBeenLastCalledWith(12, { activo: false });
  });

  it("test_should_create_a_course_and_then_its_first_cohort", async () => {
    const user = userEvent.setup();
    const NUEVA = { ...CURSO, id: 2, nombre: "Tintes naturales", slug: "tintes-naturales", modalidad: "presencial", publicado: false };
    const COHORTE = { ...EDICION, id: 8, curso: 2, nombre: "Otoño 2028", slug: "tintes-naturales-2028", lugares_ocupados: 0, tiene_inscripciones: false };
    ofertaApi.ediciones.mockImplementation((curso) => Promise.resolve({ data: curso === 1 ? [EDICION] : [] }));
    ofertaApi.planes.mockImplementation((edicion) => Promise.resolve({ data: edicion === 7 ? [PLAN_LIBRE] : [] }));
    ofertaApi.crearCurso.mockResolvedValue({ data: NUEVA });
    ofertaApi.crearEdicion.mockResolvedValue({ data: COHORTE });
    renderizar();

    await user.click(await screen.findByRole("button", { name: "+ Nueva formación" }));
    let formulario = screen.getByTestId("form-nueva-formacion");
    await user.type(within(formulario).getByLabelText("Nombre"), "Tintes naturales");
    await user.selectOptions(within(formulario).getByLabelText("Modalidad"), "presencial");
    await user.click(within(formulario).getByRole("button", { name: "Crear formación" }));

    expect(ofertaApi.crearCurso).toHaveBeenCalledWith({ nombre: "Tintes naturales", bajada: "", modalidad: "presencial" });
    expect(await screen.findByText(/todavía no tiene cohortes/)).toBeInTheDocument();
    expect(screen.getByLabelText("Publicada (se ve en el sitio)")).not.toBeChecked();
    expect(screen.queryByText("Pago único")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "+ Nueva cohorte" }));
    formulario = screen.getByTestId("form-nueva-cohorte");
    await user.type(within(formulario).getByLabelText("Nombre de la cohorte"), "Otoño 2028");
    await user.type(within(formulario).getByLabelText("Empieza"), "2028-04-03");
    await user.type(within(formulario).getByLabelText("Termina"), "2028-05-15");
    await user.click(within(formulario).getByRole("button", { name: "Crear cohorte" }));

    expect(ofertaApi.crearEdicion).toHaveBeenCalledWith({
      nombre: "Otoño 2028", fecha_inicio: "2028-04-03", fecha_fin: "2028-05-15", cupo: null, curso: 2,
    });
    expect(await screen.findByRole("link", { name: /\/inscripcion\/tintes-naturales-2028$/ })).toBeInTheDocument();
    expect(await screen.findByText("Todavía no hay planes para esta cohorte.")).toBeInTheDocument();
  });

  it("test_should_ignore_the_cohorts_of_another_course_when_they_arrive_late", async () => {
    const user = userEvent.setup();
    const OTRO = { ...CURSO, id: 2, nombre: "Tintes naturales", slug: "tintes" };
    const DE_OTRO = { ...EDICION, id: 8, curso: 2, nombre: "Tintes 2028", slug: "tintes-2028" };
    let responderPrimera;
    ofertaApi.cursos.mockResolvedValue({ data: [CURSO, OTRO] });
    ofertaApi.ediciones.mockImplementation((curso) =>
      curso === 1 ? new Promise((resolve) => { responderPrimera = resolve; }) : Promise.resolve({ data: [DE_OTRO] })
    );
    renderizar();

    await user.selectOptions(await screen.findByLabelText("Formación"), "2");
    expect(await screen.findByLabelText("Nombre de la cohorte")).toHaveValue("Tintes 2028");
    await act(async () => responderPrimera({ data: [EDICION] }));

    expect(screen.getByLabelText("Nombre de la cohorte")).toHaveValue("Tintes 2028");
  });

  it("test_should_not_keep_the_previous_cohort_when_loading_the_new_ones_fails", async () => {
    const user = userEvent.setup();
    ofertaApi.cursos.mockResolvedValue({ data: [CURSO, { ...CURSO, id: 2, nombre: "Tintes naturales", slug: "tintes" }] });
    ofertaApi.ediciones.mockImplementation((curso) => (curso === 1 ? Promise.resolve({ data: [EDICION] }) : Promise.reject(new Error("red"))));
    renderizar();

    expect(await screen.findByLabelText("Nombre de la cohorte")).toHaveValue("Cohorte abril 2027");
    await user.selectOptions(screen.getByLabelText("Formación"), "2");

    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(screen.queryByLabelText("Nombre de la cohorte")).not.toBeInTheDocument();
  });

  it("test_should_show_the_api_error_next_to_the_field", async () => {
    const user = userEvent.setup();
    ofertaApi.actualizarEdicion.mockRejectedValue({
      response: { data: { code: "cupo_menor_que_ocupados", detail: "Ya hay 3 lugares ocupados: el cupo no puede ser menor." } },
    });
    renderizar();

    await user.click(await screen.findByLabelText("Sin límite de lugares"));
    await user.type(screen.getByLabelText("Cupo"), "2");
    const cohorte = screen.getByRole("heading", { name: "Cohorte" }).closest("section");
    await user.click(within(cohorte).getByRole("button", { name: "Guardar cambios" }));

    expect(await within(cohorte).findByRole("alert")).toHaveTextContent("Ya hay 3 lugares ocupados");
  });

  it("test_should_save_the_whatsapp_number_of_the_school", async () => {
    const { escuelaApi } = await import("../api/interesadas");
    const user = userEvent.setup();
    renderizar();

    const campo = await screen.findByLabelText("WhatsApp (con código de país)");
    await user.type(campo, "+54 9 381 555-1234");
    await user.type(screen.getByLabelText("Instagram del taller"), "@sapikuna");
    const seccion = campo.closest("section");
    await user.click(within(seccion).getByRole("button", { name: "Guardar cambios" }));

    expect(escuelaApi.actualizarDatos).toHaveBeenCalledWith({
      email_contacto: "hola@sapikuna.com", whatsapp: "+54 9 381 555-1234", instagram_formacion: "", instagram_taller: "@sapikuna",
    });
  });

  it("test_should_preview_a_theme_and_save_it_for_the_whole_site", async () => {
    const { escuelaApi } = await import("../api/interesadas");
    const user = userEvent.setup();
    renderizar();

    const temas = await screen.findByRole("radiogroup", { name: "Tema del sitio" });
    expect(within(temas).getByRole("radio", { name: /Original/ })).toHaveAttribute("aria-checked", "true");
    await user.click(within(temas).getByRole("radio", { name: /Poncho tucumano/ }));

    expect(document.documentElement.dataset.tema).toBe("poncho");
    expect(screen.getByText(/todavía no se guardó/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Usar este tema en el sitio" }));

    expect(escuelaApi.actualizarDatos).toHaveBeenCalledWith({ tema: "poncho" });
    expect(await screen.findByText("Listo, el sitio ya usa este tema.")).toBeInTheDocument();
  });

  it("test_should_go_back_to_the_saved_theme_when_leaving_without_saving", async () => {
    const user = userEvent.setup();
    const { unmount } = renderizar();

    const temas = await screen.findByRole("radiogroup", { name: "Tema del sitio" });
    await user.click(within(temas).getByRole("radio", { name: /Tierra y patrimonio/ }));
    expect(document.documentElement.dataset.tema).toBe("tierra");
    unmount();

    expect(document.documentElement.dataset.tema).toBe("original");
  });
});
