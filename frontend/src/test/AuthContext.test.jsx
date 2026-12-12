import { act, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import { AuthProvider, useAuth } from "../context/AuthContext";

vi.mock("../api/auth", () => ({
  authApi: {
    csrf: vi.fn().mockResolvedValue({}),
    me: vi.fn().mockResolvedValue({ data: { id: 1, email: "rosa@ejemplo.com", permisos: {} } }),
    logout: vi.fn().mockRejectedValue({ response: { status: 403 } }),
  },
}));

function Sonda() {
  const { usuario, logout } = useAuth();
  return (
    <div>
      <span>{usuario ? usuario.email : "sin sesión"}</span>
      <button type="button" onClick={logout}>Salir</button>
    </div>
  );
}

describe("AuthContext", () => {
  it("test_should_log_out_locally_even_when_the_session_already_expired", async () => {
    render(
      <AuthProvider>
        <Sonda />
      </AuthProvider>
    );
    expect(await screen.findByText("rosa@ejemplo.com")).toBeInTheDocument();

    await act(async () => {
      screen.getByRole("button", { name: "Salir" }).click();
    });

    expect(await screen.findByText("sin sesión")).toBeInTheDocument();
  });
});
