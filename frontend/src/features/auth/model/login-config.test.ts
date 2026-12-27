import { describe, expect, it } from "vitest";
import {
  classifyPortalError,
  getAuthErrorMessage,
  getSchoolInitials,
  getSsoProviderLabel,
} from "./login-config";

describe("getSsoProviderLabel", () => {
  it("maps known providers to user-facing labels", () => {
    expect(getSsoProviderLabel("google")).toBe("Continue with Google");
    expect(getSsoProviderLabel("Microsoft")).toBe("Continue with Microsoft");
  });

  it("returns null for none or unknown providers", () => {
    expect(getSsoProviderLabel("none")).toBeNull();
    expect(getSsoProviderLabel("")).toBeNull();
  });
});

describe("getSchoolInitials", () => {
  it("extracts up to two uppercase initials", () => {
    expect(getSchoolInitials("Crystal Springs Uplands School")).toBe("CS");
    expect(getSchoolInitials("Academy")).toBe("AC");
    expect(getSchoolInitials("   ")).toBe("PD");
  });
});

describe("classifyPortalError", () => {
  it("identifies school_not_found by code or 404 status", () => {
    expect(classifyPortalError({ code: "school_not_found", status: 404 })).toBe(
      "school_not_found",
    );
    expect(classifyPortalError({ status: 404 })).toBe("school_not_found");
  });

  it("treats other errors as unavailable", () => {
    expect(classifyPortalError({ code: "backend_unavailable", status: 502 })).toBe(
      "unavailable",
    );
    expect(classifyPortalError(new Error("Network error"))).toBe("unavailable");
  });
});

describe("getAuthErrorMessage", () => {
  it("maps known auth error codes to user-facing messages", () => {
    expect(getAuthErrorMessage("domain_not_allowed")).toContain(
      "Google Workspace domain",
    );
    expect(getAuthErrorMessage("rate_limited")).toContain("15 minutes");
  });

  it("returns null for empty code and fallback for unknown code", () => {
    expect(getAuthErrorMessage(null)).toBeNull();
    expect(getAuthErrorMessage("unexpected_code")).toContain("Sign-in");
  });
});
