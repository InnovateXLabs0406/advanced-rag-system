import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "./App";

describe("App", () => {
  it("renders the sign-in foundation", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByRole("heading", { name: "Welcome back" })).toBeTruthy());
    expect(screen.getByRole("button", { name: "Sign in" })).toBeTruthy();
  });
});
