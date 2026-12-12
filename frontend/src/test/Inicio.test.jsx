import { render, screen } from "@testing-library/react";
import Inicio from "../pages/Inicio";

describe("Inicio", () => {
  it("test_should_show_the_platform_name_when_rendering_home", () => {
    render(<Inicio />);
    expect(screen.getByRole("heading", { name: "Sapikuna Formación" })).toBeInTheDocument();
  });
});
