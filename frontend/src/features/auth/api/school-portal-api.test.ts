import { afterEach, describe, expect, it, vi } from "vitest";
import {
  fetchCurrentSchool,
  SchoolPortalApiError,
} from "./school-portal-api";

describe("fetchCurrentSchool", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("returns typed school portal branding on 200", async () => {
    const payload = {
      id: "edd02bfe-6be4-4400-862d-957466ba93b3",
      name: "Crystal Springs Uplands School",
      slug: "crystal-springs",
      logo_url: "http://csus.localhost:8000/media/schools/logos/logo.png",
      timezone: "America/Los_Angeles",
      engine_version: "v1",
      sso_provider: "google",
      allow_access_code_login: true,
      billing_status: "ACTIVE" as const,
    };

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(
        new Response(JSON.stringify(payload), {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      );

    const school = await fetchCurrentSchool();
    expect(school).toEqual(payload);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const requestArg = fetchSpy.mock.calls[0]?.[0];
    const url =
      typeof requestArg === "string"
        ? requestArg
        : requestArg instanceof Request
          ? requestArg.url
          : String(requestArg);
    expect(url).toContain("/api/v1/schools/current");
  });

  it("throws SchoolPortalApiError with school_not_found on 404", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          code: "school_not_found",
          detail: "No active school is configured for this domain.",
        }),
        {
          status: 404,
          headers: { "content-type": "application/json" },
        },
      ),
    );

    await expect(fetchCurrentSchool()).rejects.toMatchObject({
      name: "SchoolPortalApiError",
      code: "school_not_found",
      status: 404,
    } satisfies Partial<SchoolPortalApiError>);
  });
});
