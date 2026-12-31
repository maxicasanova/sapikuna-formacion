import { destinoSeguro } from "../utils/destino";
import { erroresPorCampo, formatoFecha, formatoMonto, mensajeDeError, mensajeDeErrorBlob, rangoMeses } from "../utils/formato";
import { describirPlan } from "../utils/planes";
import { EDICION } from "./datos";

describe("formato", () => {
  it("test_should_format_amounts_the_argentine_way", () => {
    expect(formatoMonto("670000.00")).toBe("ARS 670.000");
    expect(formatoMonto("1500.50", "USD")).toBe("USD 1.500,5");
  });

  it("test_should_not_shift_the_day_when_formatting_a_date", () => {
    expect(formatoFecha("2027-04-01")).toBe("01/04/2027");
  });

  it("test_should_describe_the_months_of_a_cohort", () => {
    expect(rangoMeses("2027-04-05", "2027-09-17")).toBe("abril a septiembre de 2027");
  });

  it("test_should_use_the_first_field_error_when_the_api_returns_validation_errors", () => {
    const error = { response: { data: { code: "invalido", detail: "Datos inválidos.", errors: { password: ["Muy corta."] } } } };
    expect(mensajeDeError(error)).toBe("Muy corta.");
  });

  it("test_should_mark_the_password_field_when_django_rejects_the_password", () => {
    const error = { response: { data: { errors: { non_field_errors: ["La contraseña es muy común."] } } } };
    expect(erroresPorCampo(error).password).toBe("La contraseña es muy común.");
  });

  it("test_should_show_every_reason_when_django_rejects_the_password_for_several", () => {
    const error = { response: { data: { errors: { non_field_errors: ["Es muy común.", "Es completamente numérica."] } } } };
    expect(erroresPorCampo(error).password).toBe("Es muy común. Es completamente numérica.");
  });

  it("test_should_read_the_error_detail_when_a_blob_request_fails", async () => {
    const blob = new Blob([JSON.stringify({ code: "edicion_invalida", detail: "Cohorte inválida." })], { type: "application/json" });
    expect(await mensajeDeErrorBlob({ response: { data: blob } }, "genérico")).toBe("Cohorte inválida.");
  });

  it("test_should_describe_what_is_paid_today_for_each_plan", () => {
    expect(describirPlan(EDICION.planes[0]).hoy).toBe("ARS 670.000");
    expect(describirPlan(EDICION.planes[1]).precio).toBe("6 × ARS 100.000");
    expect(describirPlan(EDICION.planes[1]).hoy).toBe("ARS 90.000 (matrícula)");
  });

  it("test_should_only_redirect_inside_the_site_after_login", () => {
    expect(destinoSeguro("/panel")).toBe("/panel");
    expect(destinoSeguro("https://malo.com")).toBe("/mis-inscripciones");
    expect(destinoSeguro("//malo.com")).toBe("/mis-inscripciones");
    expect(destinoSeguro("/\\malo.com")).toBe("/mis-inscripciones");
    expect(destinoSeguro("/\t/malo.com")).toBe("/mis-inscripciones");
    expect(destinoSeguro("/confirmar-email#token=a:b-c")).toBe("/confirmar-email#token=a:b-c");
    expect(destinoSeguro(null)).toBe("/mis-inscripciones");
  });
});

describe("fechas de clases", () => {
  it("test_should_convert_between_argentina_input_and_iso", async () => {
    const { aInputLocal, desdeInputLocal, diaYHora } = await import("../utils/formato");
    expect(aInputLocal("2027-04-10T21:00:00Z")).toBe("2027-04-10T18:00");
    expect(desdeInputLocal("2027-04-10T18:00")).toBe("2027-04-10T18:00:00-03:00");
    expect(diaYHora("2027-04-10T03:00:00Z")).toBe("sábado 10/04 · 00:00");
  });
});
