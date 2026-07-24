import { describe, expect, it, vi } from "vitest";

const redirect = vi.fn();
vi.mock("next/navigation", () => ({ redirect }));

describe("Home page", () => {
  it("redirects to the project dashboard", async () => {
    const { default: HomePage } = await import("./page");
    HomePage();
    expect(redirect).toHaveBeenCalledWith("/projects");
  });
});
