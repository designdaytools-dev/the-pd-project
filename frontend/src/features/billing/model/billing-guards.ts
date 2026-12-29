import type { BillingBannerKind, SchoolBillingStatus } from "../types";

export function isSchoolSuspended(
  billingStatus: SchoolBillingStatus | null | undefined,
): boolean {
  return billingStatus === "SUSPENDED";
}

export function resolveBillingBanner(params: {
  billingStatus: SchoolBillingStatus | null | undefined;
  hasAdminSetup: boolean;
}): BillingBannerKind {
  const { billingStatus, hasAdminSetup } = params;
  if (billingStatus === "READ_ONLY") {
    return "read_only";
  }
  if (billingStatus === "PAST_DUE" && hasAdminSetup) {
    return "past_due_admin";
  }
  return "none";
}
