import type { Metadata } from "next";
import { AcademicTermsContainer } from "@/features/school-admin";

export const metadata: Metadata = {
  title: "Academic Terms | The PD Project",
};

export default function AdminTermsPage() {
  return <AcademicTermsContainer />;
}
