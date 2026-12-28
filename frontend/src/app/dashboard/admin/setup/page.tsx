import type { Metadata } from "next";
import { SchoolSetupContainer } from "@/features/school-admin";

export const metadata: Metadata = {
  title: "School Setup | The PD Project",
};

export default function AdminSetupPage() {
  return <SchoolSetupContainer />;
}
