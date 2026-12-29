"use client";

import { useQuery } from "@tanstack/react-query";
import {
  BillingApiError,
  fetchSchoolBillingOverview,
  getInvoicePdfDownloadUrl,
} from "../api/billing-api";
import {
  filterOpenInvoices,
  formatCurrencyCents,
  formatIsoDate,
  formatServicePeriod,
  getBillingStatusMeta,
  getInvoiceStatusMeta,
} from "../model/billing-formatters";
import type {
  BillingTone,
  InvoiceRowViewModel,
  SchoolInvoice,
} from "../types";

export const BILLING_OVERVIEW_QUERY_KEY = ["schools", "admin", "billing"] as const;

function mapInvoiceToRow(inv: SchoolInvoice): InvoiceRowViewModel {
  const statusMeta = getInvoiceStatusMeta(inv.status);
  const periodLabel = formatServicePeriod(inv.period_start, inv.period_end);
  const poNumber = inv.po_number.trim() || "—";
  const dueDateLabel = inv.due_date ? formatIsoDate(inv.due_date) : "Upon Receipt";
  const amountFormatted = formatCurrencyCents(inv.amount_cents, inv.currency);
  return {
    id: inv.id,
    invoiceNumber: inv.invoice_number,
    title: inv.title,
    periodLabel,
    poNumber,
    issuedDateLabel: formatIsoDate(inv.issued_date),
    dueDateLabel,
    amountFormatted,
    amountCents: inv.amount_cents,
    statusLabel: statusMeta.label,
    statusTone: statusMeta.tone,
    pdfUrl: getInvoicePdfDownloadUrl(inv.id),
    searchBlob: [
      inv.invoice_number,
      inv.title,
      inv.po_number,
      statusMeta.label,
      periodLabel,
      amountFormatted,
    ]
      .join(" ")
      .toLowerCase(),
  };
}

export function useSchoolBillingOverview(options?: { enabled?: boolean }) {
  const query = useQuery({
    queryKey: BILLING_OVERVIEW_QUERY_KEY,
    queryFn: fetchSchoolBillingOverview,
    enabled: options?.enabled ?? true,
    retry: (failureCount, error) => {
      if (
        error instanceof BillingApiError &&
        (error.status === 401 || error.status === 403 || error.status === 404)
      ) {
        return false;
      }
      return failureCount < 1;
    },
  });

  const data = query.data ?? null;
  const statusMeta = data ? getBillingStatusMeta(data.billing_status) : null;
  const invoiceRows = data ? data.invoices.map(mapInvoiceToRow) : [];
  const openInvoiceRows = data
    ? filterOpenInvoices(data.invoices).map(mapInvoiceToRow)
    : [];

  return {
    overview: data,
    statusMeta,
    renewalDateLabel: data?.subscription_ends_at
      ? formatIsoDate(data.subscription_ends_at)
      : null,
    balanceDueFormatted: data
      ? formatCurrencyCents(data.balance_due_cents, data.currency)
      : "$0.00",
    invoiceRows,
    openInvoiceRows,
    isLoading: query.isLoading,
    isError: query.isError,
    refetch: () => {
      void query.refetch();
    },
  };
}
