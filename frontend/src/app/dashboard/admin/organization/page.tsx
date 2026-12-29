import type { Metadata } from "next";
import { OrganizationContainer } from "@/features/school-admin";

export const metadata: Metadata = {
  title: "Organization | The PD Project",
};

export default function AdminOrganizationPage() {
  return <OrganizationContainer />;
}
