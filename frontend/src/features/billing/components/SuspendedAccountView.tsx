import Image from "next/image";
import { Download, Lock, LogOut, Mail } from "lucide-react";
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
import type { InvoiceRowViewModel } from "../types";

export interface SuspendedAccountViewProps {
  schoolName: string;
  schoolLogoUrl: string | null;
  schoolInitials: string;
  supportEmail: string | null;
  billingEmail: string | null;
  paymentInstructions: string | null;
  canViewAdminBilling: boolean;
  openInvoices: InvoiceRowViewModel[];
  isLoggingOut: boolean;
  onLogout: () => void;
}

export function SuspendedAccountView({
  schoolName,
  schoolLogoUrl,
  schoolInitials,
  supportEmail,
  billingEmail,
  paymentInstructions,
  canViewAdminBilling,
  openInvoices,
  isLoggingOut,
  onLogout,
}: SuspendedAccountViewProps) {
  const contactEmail = billingEmail || supportEmail;

  return (
    <div className="flex min-h-screen w-full items-center justify-center bg-background px-4 py-10">
      <Card className="w-full max-w-xl border-border bg-card">
        <CardHeader className="space-y-4 text-center">
          <div className="mx-auto flex items-center justify-center">
            {schoolLogoUrl ? (
              <Image
                src={schoolLogoUrl}
                alt={`${schoolName} logo`}
                width={140}
                height={40}
                unoptimized
                className="max-h-10 w-auto object-contain"
              />
            ) : (
              <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-primary text-sm font-semibold text-primary-foreground">
                {schoolInitials}
              </span>
            )}
          </div>

          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-full bg-destructive/10 text-destructive">
            <Lock className="h-5 w-5" aria-hidden="true" />
          </div>

          <div className="space-y-1.5">
            <CardTitle className="text-xl font-semibold text-foreground">
              Account Temporarily Suspended
            </CardTitle>
            <CardDescription className="text-sm leading-relaxed text-muted-foreground">
              Portal access for{" "}
              <span className="font-medium text-foreground">
                {schoolName || "your school"}
              </span>{" "}
              is temporarily paused due to an unpaid renewal balance. All school
              data remains safely preserved.
            </CardDescription>
          </div>
        </CardHeader>

        <CardContent className="space-y-5">
          {canViewAdminBilling && openInvoices.length > 0 && (
            <div className="space-y-2.5 rounded-lg border border-border bg-secondary/40 p-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Open Invoices
              </p>
              <div className="divide-y divide-border">
                {openInvoices.map((inv) => (
                  <div
                    key={inv.id}
                    className="flex flex-wrap items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0"
                  >
                    <div className="min-w-0 space-y-0.5">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-foreground">
                          {inv.invoiceNumber}
                        </span>
                        <Badge
                          variant="outline"
                          className={cn(
                            "text-xs font-medium",
                            getToneBadgeClasses(inv.statusTone),
                          )}
                        >
                          {inv.statusLabel}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {inv.amountFormatted} · Due {inv.dueDateLabel}
                      </p>
                    </div>

                    <Button
                      asChild
                      variant="outline"
                      size="sm"
                      className="gap-1.5 bg-card"
                    >
                      <a
                        href={inv.pdfUrl}
                        download={`${inv.invoiceNumber}.pdf`}
                      >
                        <Download className="h-3.5 w-3.5" aria-hidden="true" />
                        Download PDF
                      </a>
                    </Button>
                  </div>
                ))}
              </div>

              {paymentInstructions && (
                <p className="pt-2 whitespace-pre-line border-t border-border text-xs leading-relaxed text-muted-foreground">
                  {paymentInstructions}
                </p>
              )}
            </div>
          )}

          <div className="flex items-start gap-2.5 rounded-lg border border-border bg-secondary/30 p-3.5 text-sm text-muted-foreground">
            <Mail
              className="mt-0.5 h-4 w-4 shrink-0 text-primary"
              aria-hidden="true"
            />
            <p>
              {contactEmail ? (
                <>
                  Questions or remittance confirmation? Contact billing support
                  at{" "}
                  <a
                    href={`mailto:${contactEmail}`}
                    className="font-medium text-primary hover:underline"
                  >
                    {contactEmail}
                  </a>
                  .
                </>
              ) : (
                <>
                  Please contact your school administrator or platform billing
                  support to restore full portal access.
                </>
              )}
            </p>
          </div>

          <div className="flex justify-end pt-1">
            <Button
              type="button"
              variant="outline"
              disabled={isLoggingOut}
              onClick={onLogout}
              className="gap-2"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              {isLoggingOut ? "Signing out..." : "Sign Out"}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
