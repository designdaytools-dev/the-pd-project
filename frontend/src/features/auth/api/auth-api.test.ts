import { afterEach, describe, expect, it, vi } from "vitest";
import {
  AuthApiError,
  fetchCurrentSession,
  loginWithAccessCode,
  logoutCurrentSession,
} from "./auth-api";

const SAMPLE_SESSION = {
  school: {
    id: "11111111-1111-1111-1111-111111111111",
    name: "XYZ School",
    slug: "xyz-school",
    engine_version: "v1",
    timezone: "America/Los_Angeles",
  },
  member: {
    id: "22222222-2222-2222-2222-222222222222",
    email: "teacher@xyz.edu",
    full_name: "Jane Doe",
    role_name: "Teacher",
    role_slug: "teacher",
    data_scope: "OWN",
    division: "Upper",
    department: "Math",
  },
  module_permissions: { insights: true },
  csrf_token: "token-123",
};

describe("auth-api", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns null on 401 from /api/v1/auth/me", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ code: "unauthenticated", detail: "Auth required" }), {
        status: 401,
        headers: { "content-type": "application/json" },
      }),
    );
    await expect(fetchCurrentSession()).resolves.toBeNull();
  });

  it("posts access code and returns session", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(SAMPLE_SESSION), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );
    const session = await loginWithAccessCode("ABCD-EFGH");
    expect(session.member.email).toBe("teacher@xyz.edu");
  });

  it("throws AuthApiError on failed access code login", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ code: "rate_limited", detail: "Too many attempts." }),
        { status: 429, headers: { "content-type": "application/json" } },
      ),
    );
    await expect(loginWithAccessCode("BAD")).rejects.toMatchObject({
      name: "AuthApiError",
      code: "rate_limited",
      status: 429,
    } satisfies Partial<AuthApiError>);
  });

  it("succeeds on logout", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );
    await expect(logoutCurrentSession()).resolves.toBeUndefined();
  });
});
