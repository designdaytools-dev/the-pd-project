import type { Metadata } from "next";
import { DashboardHomeContainer } from "@/features/dashboard";

export const metadata: Metadata = {
  title: "Dashboard | The PD Project",
  description: "Your school professional development portal",
};

export default function DashboardPage() {
  return <DashboardHomeContainer />;
}
