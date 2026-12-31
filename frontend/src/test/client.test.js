import { client } from "../api/client";

describe("cliente de la API", () => {
  it("test_should_send_session_cookie_and_csrf_header_when_calling_the_api", () => {
    expect(client.defaults.baseURL).toBe("/api/v1");
    expect(client.defaults.withCredentials).toBe(true);
    expect(client.defaults.xsrfCookieName).toBe("csrftoken");
    expect(client.defaults.xsrfHeaderName).toBe("X-CSRFToken");
  });
});
