import { apiClient } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type AuthSession = components["schemas"]["AuthSessionOut"];

export const GOOGLE_SSO_START_PATH = "/api/v1/auth/google/start";

export class AuthApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "AuthApiError";
    this.code = code;
    this.status = status;
  }
}

export async function fetchCurrentSession(): Promise<AuthSession | null> {
  const { data, error, response } = await apiClient.GET("/api/v1/auth/me");
  if (response.status === 401) {
    return null;
  }
  if (error || !data) {
    throw new AuthApiError(
      error?.code ?? "unavailable",
      error?.detail ?? "Unable to load your session.",
      response.status,
    );
  }
  return data;
}

export async function loginWithAccessCode(code: string): Promise<AuthSession> {
  const { data, error, response } = await apiClient.POST(
    "/api/v1/auth/access-code",
    { body: { code } },
  );
  if (error || !data) {
    throw new AuthApiError(
      error?.code ?? "invalid_access_code",
      error?.detail ?? "Invalid or expired access code.",
      response.status,
    );
  }
  return data;
}

export async function logoutCurrentSession(): Promise<void> {
  const { response } = await apiClient.POST("/api/v1/auth/logout");
  if (!response.ok && response.status !== 401) {
    throw new AuthApiError(
      "logout_failed",
      "Unable to sign out.",
      response.status,
    );
  }
}
