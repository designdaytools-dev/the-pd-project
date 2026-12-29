"use client";

import { SuspendedAccountView } from "../components/SuspendedAccountView";
import { useSchoolBillingOverview } from "../hooks/use-billing";

export interface SuspendedAccountContainerProps {
  schoolName: string;
  schoolLogoUrl: string | null;
  schoolInitials: string;
  isLoggingOut: boolean;
  onLogout: () => void;
}

export function SuspendedAccountContainer({
  schoolName,
  schoolLogoUrl,
  schoolInitials,
  isLoggingOut,
  onLogout,
}: SuspendedAccountContainerProps) {
  // Probe /api/v1/schools/admin/billing (allowlisted on SUSPENDED):
  // succeeds with 200 for signed-in admin_setup users; settles quietly on 401/403 for teachers.
  const { overview, openInvoiceRows } = useSchoolBillingOverview();

  const remittance = overview?.remittance;
  return (
    <SuspendedAccountView
      schoolName={schoolName}
      schoolLogoUrl={schoolLogoUrl}
      schoolInitials={schoolInitials}
      supportEmail={remittance?.support_email?.trim() || null}
      billingEmail={remittance?.billing_email?.trim() || null}
      paymentInstructions={remittance?.payment_instructions?.trim() || null}
      canViewAdminBilling={Boolean(overview)}
      openInvoices={openInvoiceRows}
      isLoggingOut={isLoggingOut}
      onLogout={onLogout}
    />
  );
}
