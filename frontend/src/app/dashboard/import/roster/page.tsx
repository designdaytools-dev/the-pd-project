import type { Metadata } from "next";
import { DashboardRosterPageContainer } from "@/features/dashboard";

export const metadata: Metadata = {
  title: "Import Roster | The PD Project",
};

export default function ImportRosterPage() {
  return <DashboardRosterPageContainer mode="import" />;
}
