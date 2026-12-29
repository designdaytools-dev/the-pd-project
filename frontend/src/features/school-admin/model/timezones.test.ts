import { describe, expect, it } from "vitest";
import {
  buildTimezoneOptions,
  FALLBACK_TIMEZONES,
  listSupportedTimezones,
} from "./timezones";

describe("timezones", () => {
  it("uses supportedValuesOf when available and ensures UTC is present", () => {
    const zones = listSupportedTimezones(() => [
      "America/Los_Angeles",
      "Asia/Kolkata",
    ]);
    expect(zones).toEqual(["UTC", "America/Los_Angeles", "Asia/Kolkata"]);
  });

  it("falls back to curated IANA list when supportedValuesOf throws", () => {
    const zones = listSupportedTimezones(() => {
      throw new Error("unsupported");
    });
    expect(zones).toEqual([...FALLBACK_TIMEZONES]);
  });

  it("formats UTC offset descriptions and preserves unknown current timezone", () => {
    const winterDate = new Date("2026-01-15T12:00:00Z");
    const options = buildTimezoneOptions(
      ["UTC", "America/Los_Angeles", "Asia/Kolkata"],
      winterDate,
      "Custom/SavedZone",
    );

    expect(options[0]).toEqual({
      value: "Custom/SavedZone",
      label: "Custom/SavedZone",
      description: undefined,
    });
    expect(options.find((o) => o.value === "UTC")?.description).toBe(
      "UTC+00:00",
    );
    expect(
      options.find((o) => o.value === "America/Los_Angeles")?.description,
    ).toBe("UTC-08:00");
    expect(options.find((o) => o.value === "Asia/Kolkata")?.description).toBe(
      "UTC+05:30",
    );
  });
});
