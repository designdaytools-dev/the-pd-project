"use client";

import { AlertCircle, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { SchoolBillingView } from "../components/SchoolBillingView";
import { useSchoolBillingOverview } from "../hooks/use-billing";

export function SchoolBillingContainer() {
  const {
    overview,
    statusMeta,
    renewalDateLabel,
    balanceDueFormatted,
    invoiceRows,
    openInvoiceRows,
    isLoading,
    isError,
    refetch,
  } = useSchoolBillingOverview();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-12 w-72" />
        <div className="grid gap-4 md:grid-cols-3">
          <Skeleton className="h-[140px] rounded-xl" />
          <Skeleton className="h-[140px] rounded-xl" />
          <Skeleton className="h-[140px] rounded-xl" />
        </div>
        <Skeleton className="h-40 rounded-xl" />
        <Skeleton className="h-64 rounded-xl" />
      </div>
    );
  }

  if (isError || !overview || !statusMeta) {
    return (
      <div className="rounded-xl border border-border bg-card p-8 text-center">
        <AlertCircle
          className="mx-auto h-8 w-8 text-destructive"
          aria-hidden="true"
        />
        <p className="mt-3 text-base font-medium text-foreground">
          Unable to load billing & invoice details
        </p>
        <p className="mt-1 text-sm text-muted-foreground">
          Verify you have School Setup & Branding permissions and try again.
        </p>
        <Button
          type="button"
          variant="outline"
          className="mt-4 gap-2"
          onClick={refetch}
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          Retry
        </Button>
      </div>
    );
  }

  return (
    <SchoolBillingView
      statusLabel={statusMeta.label}
      statusTone={statusMeta.tone}
      statusDescription={statusMeta.description}
      planName={overview.plan_name}
      renewalDateLabel={renewalDateLabel}
      billingContactEmail={overview.billing_contact_email}
      balanceDueFormatted={balanceDueFormatted}
      openInvoiceCount={openInvoiceRows.length}
      remittance={overview.remittance}
      invoices={invoiceRows}
    />
  );
}
