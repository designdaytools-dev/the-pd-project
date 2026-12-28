"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { SchoolAdminRosterContainer } from "@/features/roster";
import { DashboardHeroRow } from "../components/DashboardHeroRow";
import { DashboardMainGrid } from "../components/DashboardMainGrid";
import { SummaryKpiSection } from "../components/SummaryKpiSection";
import { useDashboardShell } from "../hooks/use-dashboard-shell";
import {
  getEmptyAttentionItems,
  getEmptyPdStatusRows,
  getEmptyTrendRows,
} from "../model/dashboard-helpers";
import type { TrendTab } from "../types";

export function DashboardHomeContainer() {
  const router = useRouter();
  const [trendTab, setTrendTab] = useState<TrendTab>("teachers");
  const { session, greeting, firstName, schoolName, showImportData } =
    useDashboardShell();

  if (!session) return null;

  const permissions = session.module_permissions;
  const hasInsights = Boolean(permissions.insights);
  const hasGoals = Boolean(permissions.goals || permissions.pd_log);
  const hasManageRoster = Boolean(permissions.manage_roster);

  if (!hasInsights && !hasGoals && hasManageRoster) {
    return (
      <SchoolAdminRosterContainer
        mode="roster"
        greeting={greeting}
        firstName={firstName}
        schoolName={schoolName}
        onModeChange={(mode) =>
          router.push(
            mode === "import"
              ? "/dashboard/import/roster"
              : "/dashboard/admin/roster",
          )
        }
      />
    );
  }

  return (
    <>
      <DashboardHeroRow
        greeting={greeting}
        firstName={firstName}
        showImportData={showImportData}
        showGoals={hasGoals}
        showDivider={hasGoals && hasInsights}
        attentionItems={getEmptyAttentionItems()}
        onOpenImport={() => router.push("/dashboard/import/roster")}
      />
      {hasInsights && <SummaryKpiSection />}
      <DashboardMainGrid
        showInsights={hasInsights}
        showGoals={hasGoals}
        trendTab={trendTab}
        onTrendTabChange={setTrendTab}
        trendRows={getEmptyTrendRows(trendTab)}
        pdStatusRows={getEmptyPdStatusRows()}
      />
    </>
  );
}
