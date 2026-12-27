import { apiClient } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type SchoolPortal = components["schemas"]["SchoolPortalOut"];
export type ApiErrorBody = components["schemas"]["ErrorOut"];

export class SchoolPortalApiError extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = "SchoolPortalApiError";
    this.code = code;
    this.status = status;
  }
}

export async function fetchCurrentSchool(): Promise<SchoolPortal> {
  const { data, error, response } = await apiClient.GET(
    "/api/v1/schools/current",
  );

  if (error) {
    throw new SchoolPortalApiError(error.code, error.detail, response.status);
  }

  return data;
}
