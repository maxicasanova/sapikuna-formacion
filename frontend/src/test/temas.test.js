import { aplicarTema, TEMAS } from "../config/temas";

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

  it("test_should_define_every_theme_in_the_css", async () => {
    const fs = await import("node:fs");
    const css = fs.readFileSync(new URL("../index.css", import.meta.url), "utf8");
    for (const t of TEMAS) {
      expect(css).toContain(`[data-tema="${t.id}"]`);
    }
  });
});
