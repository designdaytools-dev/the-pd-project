import type { Metadata } from "next";
import { RolesPermissionsContainer } from "@/features/school-admin";

export const metadata: Metadata = {
  title: "Roles & Permissions | The PD Project",
};

export default function AdminRolesPage() {
  return <RolesPermissionsContainer />;
}
