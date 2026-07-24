import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusBadge } from "./ui";

describe("StatusBadge", () => {
  it("renders a textual status so color is not the only indicator", () => {
    render(<StatusBadge status="CHANGES_REQUESTED" />);
    expect(screen.getByText("CHANGES REQUESTED")).toBeDefined();
  });
});
