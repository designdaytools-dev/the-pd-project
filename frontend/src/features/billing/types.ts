import type { components } from "@/lib/api/schema";

export type SchoolBillingOverview =
  components["schemas"]["SchoolBillingOverviewOut"];
export type SchoolInvoice = components["schemas"]["SchoolInvoiceOut"];
export type PlatformRemittance = components["schemas"]["PlatformRemittanceOut"];
export type SchoolBillingStatus = SchoolBillingOverview["billing_status"];
export type SchoolInvoiceStatus = SchoolInvoice["status"];

export type BillingBannerKind = "none" | "past_due_admin" | "read_only";

export type BillingTone =
  | "success"
  | "warning"
  | "info"
  | "destructive"
  | "neutral";

export interface InvoiceRowViewModel {
  id: string;
  invoiceNumber: string;
  title: string;
  periodLabel: string;
  poNumber: string;
  issuedDateLabel: string;
  dueDateLabel: string;
  amountFormatted: string;
  amountCents: number;
  statusLabel: string;
  statusTone: BillingTone;
  pdfUrl: string;
  searchBlob: string;
}
