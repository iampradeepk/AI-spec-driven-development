import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, apiRequest } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("apiRequest", () => {
  it("returns JSON for a successful response", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ total: 0 }), { status: 200 })));
    await expect(apiRequest<{ total: number }>("/projects")).resolves.toEqual({ total: 0 });
  });

  it("preserves stable domain error codes", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ error: { code: "NOT_FOUND", message: "Project was not found" } }), { status: 404 })));
    await expect(apiRequest("/projects/missing")).rejects.toMatchObject({
      code: "NOT_FOUND",
      status: 404,
    } satisfies Partial<ApiError>);
  });
});
