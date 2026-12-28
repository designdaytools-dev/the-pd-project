"use client";

import { useRouter } from "next/navigation";
import { SchoolAdminRosterContainer } from "@/features/roster";
import { useDashboardShell } from "../hooks/use-dashboard-shell";

export function DashboardRosterPageContainer({
  mode,
}: {
  mode: "roster" | "import";
}) {
  const router = useRouter();
  const { session, greeting, firstName, schoolName } = useDashboardShell();

  if (!session) return null;

  return (
    <SchoolAdminRosterContainer
      mode={mode}
      greeting={greeting}
      firstName={firstName}
      schoolName={schoolName}
      onModeChange={(nextMode) =>
        router.push(
          nextMode === "import"
            ? "/dashboard/import/roster"
            : "/dashboard/admin/roster",
        )
      }
    />
  );
}
