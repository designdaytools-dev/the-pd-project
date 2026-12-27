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
