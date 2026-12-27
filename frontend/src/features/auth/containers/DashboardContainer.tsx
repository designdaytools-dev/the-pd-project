"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { DashboardShell } from "../components/DashboardShell";
import { useAuthSession, useLogout } from "../hooks/use-auth";

export function DashboardContainer() {
  const router = useRouter();
  const { data: session, isLoading, isError } = useAuthSession();
  const logoutMutation = useLogout();

  useEffect(() => {
    if (!isLoading && (isError || session === null)) {
      router.replace("/login");
    }
  }, [isLoading, isError, session, router]);

  function handleLogout() {
    logoutMutation.mutate(undefined, {
      onSuccess: () => {
        router.replace("/login");
      },
    });
  }

  return (
    <DashboardShell
      session={session ?? null}
      isLoading={isLoading}
      isLoggingOut={logoutMutation.isPending}
      onLogout={handleLogout}
    />
  );
}
