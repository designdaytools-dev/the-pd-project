import type { Metadata } from "next";
import { AccessCodesContainer } from "@/features/school-admin";

export const metadata: Metadata = {
  title: "Backup Access Codes | The PD Project",
};

export default function AdminAccessCodesPage() {
  return <AccessCodesContainer />;
}
