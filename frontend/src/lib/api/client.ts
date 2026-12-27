import createClient from "openapi-fetch";
import type { paths } from "./schema";

// Paths in schema.d.ts already include /api/v1; in the browser use same-origin
// so the Next.js proxy preserves the tenant Host header without CORS.
const baseUrl = typeof window === "undefined" ? "http://localhost:3000" : "";

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

export function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((entry) => entry.startsWith("csrftoken="));
  return match ? decodeURIComponent(match.slice("csrftoken=".length)) : null;
}

export const apiClient = createClient<paths>({
  baseUrl,
  credentials: "include",
  fetch: (request) => globalThis.fetch(request),
});

apiClient.use({
  onRequest({ request }) {
    if (!SAFE_METHODS.has(request.method.toUpperCase())) {
      const token = readCsrfCookie();
      if (token && !request.headers.has("X-CSRFToken")) {
        request.headers.set("X-CSRFToken", token);
      }
    }
    return request;
  },
});
