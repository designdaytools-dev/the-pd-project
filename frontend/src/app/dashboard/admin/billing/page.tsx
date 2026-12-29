import type { Metadata } from "next";
import { SchoolBillingContainer } from "@/features/billing";

export const metadata: Metadata = {
  title: "Billing & Invoices | The PD Project",
};

export default function AdminBillingPage() {
  return <SchoolBillingContainer />;
}
