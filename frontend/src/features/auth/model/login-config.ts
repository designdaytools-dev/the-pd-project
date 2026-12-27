export type PortalErrorKind = "school_not_found" | "unavailable";

export function getSsoProviderLabel(provider: string): string | null {
  switch (provider.toLowerCase()) {
    case "google":
      return "Continue with Google";
    case "microsoft":
      return "Continue with Microsoft";
    default:
      return null;
  }
}

export function getSchoolInitials(name: string): string {
  const words = name
    .trim()
    .split(/\s+/)
    .filter((word) => word.length > 0);
  if (words.length === 0) return "PD";
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return `${words[0][0]}${words[1][0]}`.toUpperCase();
}

export function classifyPortalError(error: unknown): PortalErrorKind {
  if (typeof error === "object" && error !== null) {
    const record = error as { code?: unknown; status?: unknown };
    if (record.code === "school_not_found" || record.status === 404) {
      return "school_not_found";
    }
  }
  return "unavailable";
}

const AUTH_ERROR_MESSAGES: Record<string, string> = {
  oauth_cancelled: "Google sign-in was cancelled. Please try again.",
  invalid_oauth_state:
    "Your sign-in session expired. Please start sign-in again.",
  oauth_exchange_failed:
    "Could not verify your Google sign-in. Please try again.",
  oauth_userinfo_failed:
    "Could not load your Google account details. Please try again.",
  email_not_verified:
    "Your Google email address must be verified before signing in.",
  domain_not_allowed:
    "Your Google Workspace domain is not authorized for this school.",
  member_not_found:
    "No active staff account was found for your email at this school.",
  sso_not_enabled: "Google Workspace sign-in is not enabled for this school.",
  sso_not_configured:
    "Google Workspace sign-in is not yet configured. Use an access code or contact your administrator.",
  invalid_access_code:
    "That access code is invalid or has expired. Please check it or request a new one.",
  access_code_disabled:
    "Access code sign-in is disabled for this school.",
  rate_limited:
    "Too many failed attempts. Please wait 15 minutes and try again.",
  tenant_mismatch:
    "Your previous session belonged to a different school. Please sign in again.",
  csrf_failed: "Your session token expired. Please refresh and try again.",
};

export function getAuthErrorMessage(code: string | null): string | null {
  if (!code) return null;
  return (
    AUTH_ERROR_MESSAGES[code] ??
    "Sign-in could not be completed. Please try again."
  );
}
