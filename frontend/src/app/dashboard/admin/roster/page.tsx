import type { Metadata } from "next";
import { DashboardRosterPageContainer } from "@/features/dashboard";

export const metadata: Metadata = {
  title: "Staff Directory | The PD Project",
};

export default function AdminRosterPage() {
  return <DashboardRosterPageContainer mode="roster" />;
}
