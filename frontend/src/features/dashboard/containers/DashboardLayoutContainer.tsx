"use client";

import { useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import {
  BillingLockBanner,
  isSchoolSuspended,
  resolveBillingBanner,
  SuspendedAccountContainer,
} from "@/features/billing";
import { DashboardFrame } from "../components/DashboardFrame";
import {
  DashboardErrorState,
  DashboardSkeleton,
} from "../components/DashboardSkeleton";
import { useDashboardShell } from "../hooks/use-dashboard-shell";
import { filterSidebarGroups } from "../model/dashboard-helpers";
import {
  getFilteredNavSections,
  resolveActiveNavFromPath,
} from "../model/nav-config";
import type { DashboardNavId } from "../types";

export function DashboardLayoutContainer({
  children,
}: {
  children: ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const [isRailExpanded, setIsRailExpanded] = useState(false);
  const [sidebarSearch, setSidebarSearch] = useState("");

  const {
    session,
    billingStatus,
    isSchoolLoading,
    isLoading,
    isError,
    refetchSession,
    isLoggingOut,
    logout,
    userInitials,
    schoolName,
    schoolLogoUrl,
    schoolInitials,
    dataScopeLabel,
    navItems,
  } = useDashboardShell();

  function handleLogout() {
    logout(undefined, {
      onSettled: () => {
        router.replace("/login");
      },
    });
  }

  useEffect(() => {
    if (
      !isSchoolSuspended(billingStatus) &&
      !isLoading &&
      !isError &&
      session === null
    ) {
      router.replace("/login");
    }
  }, [billingStatus, isLoading, isError, session, router]);

  if (isSchoolSuspended(billingStatus)) {
    return (
      <SuspendedAccountContainer
        schoolName={schoolName}
        schoolLogoUrl={schoolLogoUrl}
        schoolInitials={schoolInitials}
        isLoggingOut={isLoggingOut}
        onLogout={handleLogout}
      />
    );
  }

  if (isLoading || (isError && isSchoolLoading)) {
    return <DashboardSkeleton />;
  }

  if (isError) {
    return <DashboardErrorState onRetry={refetchSession} />;
  }

  if (!session) {
    return <DashboardSkeleton />;
  }

  const permissions = session.module_permissions;
  const hasAdminSetup = Boolean(permissions.admin_setup);
  const bannerKind = resolveBillingBanner({ billingStatus, hasAdminSetup });
  const sections = getFilteredNavSections(permissions);
  const { sectionId, subItemId } = resolveActiveNavFromPath(
    pathname,
    permissions,
  );
  const activeSection =
    sections.find((section) => section.id === sectionId) ?? sections[0];
  const filteredGroups = filterSidebarGroups(
    activeSection?.groups ?? [],
    sidebarSearch,
  );

  function handleSelectNav(id: DashboardNavId) {
    setSidebarSearch("");
    const target = sections.find((section) => section.id === id);
    if (target) {
      router.push(target.href);
    }
    if (id !== "home") {
      setIsRailExpanded(true);
    }
  }

  return (
    <DashboardFrame
      schoolName={schoolName}
      schoolLogoUrl={schoolLogoUrl}
      schoolInitials={schoolInitials}
      userName={session.member.full_name || session.member.email}
      userEmail={session.member.email}
      userInitials={userInitials}
      roleName={session.member.role_name}
      dataScopeLabel={dataScopeLabel}
      navItems={navItems}
      activeNavId={sectionId}
      sidebarHeading={activeSection?.label ?? "Dashboard"}
      sidebarGroups={filteredGroups}
      activeSubItemId={subItemId}
      sidebarSearch={sidebarSearch}
      isRailExpanded={isRailExpanded}
      isLoggingOut={isLoggingOut}
      onSelectNav={handleSelectNav}
      onSelectSubItem={() => {}}
      onSidebarSearchChange={setSidebarSearch}
      onToggleRail={() => setIsRailExpanded((prev) => !prev)}
      onLogout={handleLogout}
      topBanner={
        <BillingLockBanner kind={bannerKind} hasAdminSetup={hasAdminSetup} />
      }
    >
      {children}
    </DashboardFrame>
  );
}
