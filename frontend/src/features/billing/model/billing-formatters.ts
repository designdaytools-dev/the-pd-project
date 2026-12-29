import type {
  BillingTone,
  SchoolBillingStatus,
  SchoolInvoice,
  SchoolInvoiceStatus,
} from "../types";

const utcDateFormatter = new Intl.DateTimeFormat("en-US", {
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});

export function formatCurrencyCents(
  amountCents: number,
  currency = "USD",
): string {
  const code = (currency || "USD").toUpperCase();
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: code,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amountCents / 100);
}

export function formatIsoDate(isoDate: string | null | undefined): string {
  if (!isoDate) return "—";
  const parts = isoDate.split("-");
  if (parts.length !== 3) return isoDate;
  const year = Number(parts[0]);
  const month = Number(parts[1]);
  const day = Number(parts[2]);
  if (
    !Number.isInteger(year) ||
    !Number.isInteger(month) ||
    !Number.isInteger(day) ||
    month < 1 ||
    month > 12 ||
    day < 1 ||
    day > 31
  ) {
    return isoDate;
  }
  return utcDateFormatter.format(new Date(Date.UTC(year, month - 1, day)));
}

export function formatServicePeriod(
  periodStart: string | null | undefined,
  periodEnd: string | null | undefined,
): string {
  if (periodStart && periodEnd) {
    return `${formatIsoDate(periodStart)} – ${formatIsoDate(periodEnd)}`;
  }
  if (periodStart) return `From ${formatIsoDate(periodStart)}`;
  if (periodEnd) return `Through ${formatIsoDate(periodEnd)}`;
  return "—";
}

export function getBillingStatusMeta(status: SchoolBillingStatus): {
  label: string;
  tone: BillingTone;
  description: string;
} {
  switch (status) {
    case "ACTIVE":
      return {
        label: "Active",
        tone: "success",
        description: "Full platform access enabled",
      };
    case "PAST_DUE":
      return {
        label: "Past Due",
        tone: "warning",
        description: "Full access continues while balance is open",
      };
    case "READ_ONLY":
      return {
        label: "Read-Only",
        tone: "info",
        description: "Viewing and exports enabled; edits paused",
      };
    case "SUSPENDED":
      return {
        label: "Suspended",
        tone: "destructive",
        description: "Portal access paused pending payment",
      };
  }
}

export function getInvoiceStatusMeta(status: SchoolInvoiceStatus): {
  label: string;
  tone: BillingTone;
} {
  switch (status) {
    case "PAID":
      return { label: "Paid", tone: "success" };
    case "SENT":
      return { label: "Open", tone: "info" };
    case "OVERDUE":
      return { label: "Overdue", tone: "destructive" };
    case "VOID":
      return { label: "Void", tone: "neutral" };
  }
}

export function getToneBadgeClasses(tone: BillingTone): string {
  switch (tone) {
    case "success":
      return "border-transparent bg-success-subtle text-success";
    case "warning":
      return "border-transparent bg-warning-subtle text-warning";
    case "info":
      return "border-transparent bg-primary/10 text-primary";
    case "destructive":
      return "border-transparent bg-destructive/10 text-destructive";
    case "neutral":
      return "border-border bg-secondary text-muted-foreground";
  }
}

export function filterOpenInvoices(
  invoices: readonly SchoolInvoice[],
): SchoolInvoice[] {
  return invoices.filter(
    (inv) => inv.status === "SENT" || inv.status === "OVERDUE",
  );
}
