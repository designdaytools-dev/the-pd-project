import { apiClient } from "@/lib/api/client";
import type { SchoolBillingOverview } from "../types";

export class BillingApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "BillingApiError";
    this.status = status;
  }
}

export async function fetchSchoolBillingOverview(): Promise<SchoolBillingOverview> {
  const { data, response } = await apiClient.GET(
    "/api/v1/schools/admin/billing",
  );
  if (!response.ok || !data) {
    throw new BillingApiError(
      "Unable to load school billing details.",
      response.status,
    );
  }
  return data;
}

export function getInvoicePdfDownloadUrl(invoiceId: string): string {
  return `/api/v1/schools/admin/billing/invoices/${encodeURIComponent(invoiceId)}/pdf`;
}
