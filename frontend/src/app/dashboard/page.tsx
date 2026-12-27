import type { Metadata } from "next";
import { DashboardContainer } from "@/features/auth";

export const metadata: Metadata = {
  title: "Dashboard | The PD Project",
  description: "Your school professional development portal",
};

export default function DashboardPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-background px-4 py-12">
      <DashboardContainer />
    </main>
  );
}
