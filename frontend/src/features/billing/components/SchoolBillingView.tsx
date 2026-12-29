"use client";

import { useMemo } from "react";
import type { ColumnDef } from "@tanstack/react-table";
import {
  Building2,
  CalendarClock,
  CircleDollarSign,
  Download,
  Mail,
  ShieldCheck,
} from "lucide-react";
import { DataTable } from "@/components/data-table/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { StatCard } from "@/components/StatCard";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { getToneBadgeClasses } from "../model/billing-formatters";
import type {
  BillingTone,
  InvoiceRowViewModel,
  PlatformRemittance,
} from "../types";

export interface SchoolBillingViewProps {
  statusLabel: string;
  statusTone: BillingTone;
  statusDescription: string;
  planName: string;
  renewalDateLabel: string | null;
  billingContactEmail: string;
  balanceDueFormatted: string;
  openInvoiceCount: number;
  remittance: PlatformRemittance;
  invoices: InvoiceRowViewModel[];
}

function getIconToneClasses(tone: BillingTone): string {
  switch (tone) {
    case "success":
      return "bg-success-subtle text-success";
    case "warning":
      return "bg-warning-subtle text-warning";
    case "destructive":
      return "bg-destructive/10 text-destructive";
    case "info":
    case "neutral":
      return "bg-primary/10 text-primary";
  }
}

export function SchoolBillingView({
  statusLabel,
  statusTone,
  statusDescription,
  planName,
  renewalDateLabel,
  billingContactEmail,
  balanceDueFormatted,
  openInvoiceCount,
  remittance,
  invoices,
}: SchoolBillingViewProps) {
  const columns = useMemo<ColumnDef<InvoiceRowViewModel>[]>(
    () => [
      {
        accessorKey: "invoiceNumber",
        header: "Invoice #",
        accessorFn: (row) => row.searchBlob,
        cell: ({ row }) => (
          <div className="space-y-0.5">
            <p className="font-medium text-foreground">
              {row.original.invoiceNumber}
            </p>
            <p className="text-xs text-muted-foreground">
              {row.original.title}
            </p>
          </div>
        ),
      },
      {
        accessorKey: "periodLabel",
        header: "Period",
        cell: ({ row }) => (
          <span className="text-sm text-muted-foreground">
            {row.original.periodLabel}
          </span>
        ),
      },
      {
        accessorKey: "poNumber",
        header: "PO #",
        cell: ({ row }) => (
          <span className="text-sm text-foreground">
            {row.original.poNumber}
          </span>
        ),
      },
      {
        accessorKey: "dueDateLabel",
        header: "Due Date",
        cell: ({ row }) => (
          <span className="text-sm text-foreground">
            {row.original.dueDateLabel}
          </span>
        ),
      },
      {
        accessorKey: "amountCents",
        header: "Amount",
        cell: ({ row }) => (
          <span className="font-medium text-foreground">
            {row.original.amountFormatted}
          </span>
        ),
      },
      {
        accessorKey: "statusLabel",
        header: "Status",
        cell: ({ row }) => (
          <Badge
            variant="outline"
            className={cn(
              "font-medium",
              getToneBadgeClasses(row.original.statusTone),
            )}
          >
            {row.original.statusLabel}
          </Badge>
        ),
      },
      {
        id: "actions",
        header: "",
        enableSorting: false,
        cell: ({ row }) => (
          <div className="flex justify-end">
            <Button asChild variant="outline" size="sm" className="gap-1.5">
              <a
                href={row.original.pdfUrl}
                download={`${row.original.invoiceNumber}.pdf`}
                aria-label={`Download PDF for invoice ${row.original.invoiceNumber}`}
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                Download PDF
              </a>
            </Button>
          </div>
        ),
      },
    ],
    [],
  );

  const instructionsText =
    remittance.payment_instructions.trim() ||
    `Please remit payment by check or ACH payable to ${remittance.company_name} and include your invoice number on the remittance memo.`;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Billing & Invoices"
        subtitle="Review your school license status, payment remittance details, and downloadable PDF invoices."
      />

      <div className="grid gap-4 md:grid-cols-3">
        <StatCard
          label="Account Status"
          value={statusLabel}
          icon={<ShieldCheck className="h-5 w-5" aria-hidden="true" />}
          iconContainerClassName={getIconToneClasses(statusTone)}
          footer={
            <div className="flex flex-wrap items-center gap-2">
              <Badge
                variant="outline"
                className={cn("font-medium", getToneBadgeClasses(statusTone))}
              >
                {statusLabel}
              </Badge>
              <span className="truncate text-xs text-muted-foreground">
                {statusDescription}
              </span>
            </div>
          }
        />

        <StatCard
          label="Current Plan"
          value={planName}
          icon={<CalendarClock className="h-5 w-5" aria-hidden="true" />}
          footer={
            <span className="text-xs text-muted-foreground">
              {renewalDateLabel
                ? `Renewal date: ${renewalDateLabel}`
                : "Annual contract — renewal date scheduled upon invoicing"}
            </span>
          }
        />

        <StatCard
          label="Balance Due (USD)"
          value={balanceDueFormatted}
          icon={<CircleDollarSign className="h-5 w-5" aria-hidden="true" />}
          iconContainerClassName={
            openInvoiceCount > 0
              ? "bg-warning-subtle text-warning"
              : "bg-success-subtle text-success"
          }
          footer={
            <span className="text-xs text-muted-foreground">
              {openInvoiceCount === 0
                ? "All issued invoices are settled"
                : `${openInvoiceCount} open ${openInvoiceCount === 1 ? "invoice" : "invoices"}`}
            </span>
          }
        />
      </div>

      <Card className="border-border bg-card">
        <CardHeader className="pb-3">
          <CardTitle className="text-base font-semibold text-foreground">
            Payment & Remittance Instructions
          </CardTitle>
          <CardDescription>
            Payable to {remittance.company_name}
            {billingContactEmail
              ? ` · School billing contact: ${billingContactEmail}`
              : ""}
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-3">
          <div className="rounded-lg border border-border bg-secondary/40 p-3.5 md:col-span-2">
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              Check / ACH Instructions
            </p>
            <p className="mt-1.5 whitespace-pre-line text-sm leading-relaxed text-foreground">
              {instructionsText}
            </p>
          </div>

          <div className="space-y-3 rounded-lg border border-border bg-secondary/40 p-3.5 text-sm">
            {remittance.mailing_address.trim() && (
              <div className="flex items-start gap-2.5">
                <Building2
                  className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground"
                  aria-hidden="true"
                />
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                    Mailing Address
                  </p>
                  <p className="mt-0.5 whitespace-pre-line text-foreground">
                    {remittance.mailing_address}
                  </p>
                </div>
              </div>
            )}

            {(remittance.billing_email || remittance.support_email) && (
              <div className="flex items-start gap-2.5">
                <Mail
                  className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground"
                  aria-hidden="true"
                />
                <div className="space-y-1">
                  <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                    Billing Support
                  </p>
                  {remittance.billing_email && (
                    <a
                      href={`mailto:${remittance.billing_email}`}
                      className="block font-medium text-primary hover:underline"
                    >
                      {remittance.billing_email}
                    </a>
                  )}
                  {remittance.support_email &&
                    remittance.support_email !== remittance.billing_email && (
                      <a
                        href={`mailto:${remittance.support_email}`}
                        className="block text-muted-foreground hover:text-foreground hover:underline"
                      >
                        {remittance.support_email}
                      </a>
                    )}
                </div>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      <DataTable
        title="Invoice History"
        columns={columns}
        data={invoices}
        searchPlaceholder="Search invoices by number, PO #, period, or status..."
        emptyMessage="No invoices have been issued for your school yet."
        pageSize={8}
      />
    </div>
  );
}
