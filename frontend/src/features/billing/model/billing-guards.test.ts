import { describe, expect, it } from "vitest";
import { isSchoolSuspended, resolveBillingBanner } from "./billing-guards";

describe("billing-guards", () => {
  it("shows PAST_DUE warning banner only to admin_setup users and never to teachers", () => {
    expect(
      resolveBillingBanner({
        billingStatus: "PAST_DUE",
        hasAdminSetup: true,
      }),
    ).toBe("past_due_admin");

    expect(
      resolveBillingBanner({
        billingStatus: "PAST_DUE",
        hasAdminSetup: false,
      }),
    ).toBe("none");
  });

  it("shows calm READ_ONLY banner to all signed-in roles", () => {
    expect(
      resolveBillingBanner({
        billingStatus: "READ_ONLY",
        hasAdminSetup: true,
      }),
    ).toBe("read_only");

    expect(
      resolveBillingBanner({
        billingStatus: "READ_ONLY",
        hasAdminSetup: false,
      }),
    ).toBe("read_only");
  });

  it("shows no banner when ACTIVE or undefined, and detects SUSPENDED full-page lock", () => {
    expect(
      resolveBillingBanner({
        billingStatus: "ACTIVE",
        hasAdminSetup: true,
      }),
    ).toBe("none");
    expect(
      resolveBillingBanner({
        billingStatus: undefined,
        hasAdminSetup: true,
      }),
    ).toBe("none");

    expect(isSchoolSuspended("SUSPENDED")).toBe(true);
    expect(isSchoolSuspended("READ_ONLY")).toBe(false);
    expect(isSchoolSuspended("PAST_DUE")).toBe(false);
    expect(isSchoolSuspended("ACTIVE")).toBe(false);
  });
});
