import { Suspense } from "react";
import type { Metadata } from "next";
import { LoginContainer } from "@/features/auth";

export const metadata: Metadata = {
  title: "Sign in | The PD Project",
  description: "Sign in to your school's professional development portal",
};

export default function LoginPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-background px-4 py-12">
      <Suspense fallback={null}>
        <LoginContainer />
      </Suspense>
    </main>
  );
}
