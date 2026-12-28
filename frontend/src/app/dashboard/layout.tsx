import type { ReactNode } from "react";
import { DashboardLayoutContainer } from "@/features/dashboard";

export default function DashboardLayout({
  children,
}: {
  children: ReactNode;
}) {
  return <DashboardLayoutContainer>{children}</DashboardLayoutContainer>;
}
