import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { aplicarTema, previsualizarTema, TEMAS, terminarVistaPrevia } from "../config/temas";

describe("temas", () => {
  afterEach(() => {
    delete document.documentElement.dataset.tema;
    localStorage.clear();
  });

  it("test_should_apply_and_remember_a_known_theme", () => {
    expect(aplicarTema("tierra")).toBe("tierra");
    expect(document.documentElement.dataset.tema).toBe("tierra");
    expect(localStorage.getItem("sapikuna-tema")).toBe("tierra");
  });

  it("test_should_fall_back_to_the_original_when_the_theme_is_unknown", () => {
    expect(aplicarTema("<script>")).toBe("original");
    expect(document.documentElement.dataset.tema).toBe("original");
  });

  it("test_should_define_every_theme_in_the_css", () => {
    // Vitest corre desde frontend/ (los imports de CSS vienen vacíos en los tests).
    const css = readFileSync(resolve(process.cwd(), "src/index.css"), "utf8");
    for (const t of TEMAS) {
      expect(css).toContain(`[data-tema="${t.id}"]`);
    }
  });

  it("test_should_not_remember_a_preview_nor_let_the_saved_theme_overwrite_it", () => {
    aplicarTema("original");
    previsualizarTema("tierra");
    expect(document.documentElement.dataset.tema).toBe("tierra");
    expect(localStorage.getItem("sapikuna-tema")).toBe("original");

    // La respuesta de la portada llega tarde: no pisa la vista previa.
    aplicarTema("original");
    expect(document.documentElement.dataset.tema).toBe("tierra");

    terminarVistaPrevia("original");
    expect(document.documentElement.dataset.tema).toBe("original");
  });
});
