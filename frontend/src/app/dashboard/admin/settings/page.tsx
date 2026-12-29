import type { Metadata } from "next";
import { SchoolSettingsContainer } from "@/features/school-admin";

export const metadata: Metadata = {
  title: "General Settings | The PD Project",
};

export default function AdminSettingsPage() {
  return <SchoolSettingsContainer />;
}
