import { fireEvent, render, screen } from "@testing-library/react";
import Seccion from "../components/configuracion/Seccion";
import { hayErrorEn } from "../utils/erroresPagina";

describe("Seccion", () => {
  it("test_should_start_closed_on_mobile_and_open_when_the_header_is_pressed", () => {
    render(<Seccion plegable titulo="Portada"><p>campos</p></Seccion>);
    const contenido = screen.getByText("campos").parentElement;
    expect(contenido).toHaveClass("hidden", "sm:flex");

    fireEvent.click(screen.getByRole("button", { name: "Abrir Portada" }));
    expect(contenido).not.toHaveClass("hidden");
    expect(screen.getByRole("button", { name: "Cerrar Portada" })).toHaveAttribute("aria-expanded", "true");
  });

  it("test_should_open_when_a_field_inside_is_invalid", () => {
    render(<Seccion plegable titulo="Portada"><input aria-label="Link" type="url" defaultValue="mal" /></Seccion>);
    fireEvent.invalid(screen.getByLabelText("Link"));
    expect(screen.getByRole("button", { name: "Cerrar Portada" })).toBeInTheDocument();
  });

  it("test_should_open_when_the_server_rejects_a_field_inside", () => {
    const { rerender } = render(<Seccion plegable titulo="Portada" conError={false} />);
    expect(screen.getByRole("button", { name: "Abrir Portada" })).toBeInTheDocument();
    rerender(<Seccion plegable titulo="Portada" conError />);
    expect(screen.getByRole("button", { name: "Cerrar Portada" })).toBeInTheDocument();
  });

  it("test_should_have_no_toggle_when_it_is_not_collapsible", () => {
    render(<Seccion titulo="Contacto"><p>campos</p></Seccion>);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });
});

describe("hayErrorEn", () => {
  it("test_should_find_nested_errors_only_in_the_given_keys", () => {
    const errores = { programa: { bloques: { 1: { titulo: ["Muy largo."] } } } };
    expect(hayErrorEn(errores, "programa")).toBe(true);
    expect(hayErrorEn(errores, "etiqueta", "chips")).toBe(false);
    expect(hayErrorEn({}, "programa")).toBe(false);
  });
});
