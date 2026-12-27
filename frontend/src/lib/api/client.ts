import createClient from "openapi-fetch";
import type { paths } from "./schema";

// Paths in schema.d.ts already include /api/v1; in the browser use same-origin
// so the Next.js proxy preserves the tenant Host header without CORS.
const baseUrl = typeof window === "undefined" ? "http://localhost:3000" : "";

export const apiClient = createClient<paths>({
  baseUrl,
  credentials: "include",
  fetch: (request) => globalThis.fetch(request),
});
