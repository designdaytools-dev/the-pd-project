import Link from "next/link";
import { AlertTriangle, Eye } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { BillingBannerKind } from "../types";

export interface BillingLockBannerProps {
  kind: BillingBannerKind;
  hasAdminSetup: boolean;
}

export function BillingLockBanner({
  kind,
  hasAdminSetup,
}: BillingLockBannerProps) {
  if (kind === "none") {
    return null;
  }

  if (kind === "past_due_admin") {
    return (
      <div
        role="status"
        className="flex flex-wrap items-center justify-between gap-3 border-b border-border bg-warning-subtle/70 px-5 py-2.5 text-sm text-foreground"
      >
        <div className="flex items-center gap-2.5">
          <AlertTriangle
            className="h-4 w-4 shrink-0 text-warning"
            aria-hidden="true"
          />
          <p>
            <span className="font-medium">Invoice past due:</span> Full school
            access remains active. Please review open invoices and remittance
            details to avoid service interruption.
          </p>
        </div>
        <Button asChild variant="outline" size="sm" className="h-8 bg-card">
          <Link href="/dashboard/admin/billing">View Billing & Invoices</Link>
        </Button>
      </div>
    );
  }

  return (
    <div
      role="status"
      className="flex flex-wrap items-center justify-between gap-3 border-b border-border bg-primary/5 px-5 py-2.5 text-sm text-foreground"
    >
      <div className="flex items-center gap-2.5">
        <Eye className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
        <p>
          <span className="font-medium">Read-only mode:</span> You can continue
          viewing dashboards and exporting reports while editing is temporarily
          paused.
        </p>
      </div>
      {hasAdminSetup && (
        <Button asChild variant="outline" size="sm" className="h-8 bg-card">
          <Link href="/dashboard/admin/billing">Billing & Invoices</Link>
        </Button>
      )}
    </div>
  );
}
