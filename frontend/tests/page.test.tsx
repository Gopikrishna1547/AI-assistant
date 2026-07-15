import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Home from "../app/page";

describe("project scaffold page", () => {
  it("identifies the product and its honest implementation status", () => {
    render(<Home />);

    expect(
      screen.getByRole("heading", { name: "Advanced AI Excel Expert Assistant" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/intentionally reserved for reviewed future phases/i)).toBeVisible();
    expect(screen.getByText(/does not accept files or execute formulas/i)).toBeVisible();
  });
});
