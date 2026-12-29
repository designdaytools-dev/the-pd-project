"use client";

import { useSyncExternalStore } from "react";
import {
  useAuthSession,
  useCurrentSchool,
  useLogout,
} from "@/features/auth";
import {
  canImportData,
  formatDataScope,
  getFirstName,
  getInitials,
  getTimeOfDayGreeting,
} from "../model/dashboard-helpers";
import { getVisibleRailItems } from "../model/nav-config";

const subscribeNoop = () => () => {};
let cachedClientGreeting: string | null = null;

function getClientGreetingSnapshot(): string {
  if (cachedClientGreeting === null) {
    cachedClientGreeting = getTimeOfDayGreeting(new Date().getHours());
  }
  return cachedClientGreeting;
}

function getServerGreetingSnapshot(): string {
  return "Welcome";
}

export function useDashboardShell() {
  const sessionQuery = useAuthSession();
  const schoolQuery = useCurrentSchool();
  const logoutMutation = useLogout();
  const greeting = useSyncExternalStore(
    subscribeNoop,
    getClientGreetingSnapshot,
    getServerGreetingSnapshot,
  );

  const session = sessionQuery.data ?? null;
  const member = session?.member ?? null;
  const schoolName = schoolQuery.school?.name ?? session?.school.name ?? "";
  const schoolLogoUrl = schoolQuery.school?.logo_url ?? null;
  const billingStatus = schoolQuery.school?.billing_status ?? null;
  const permissions = session?.module_permissions;

  return {
    session,
    billingStatus,
    isSchoolLoading: schoolQuery.isLoading,
    isLoading: sessionQuery.isLoading,
    isError: sessionQuery.isError,
    refetchSession: () => {
      void sessionQuery.refetch();
    },
    isLoggingOut: logoutMutation.isPending,
    logout: logoutMutation.mutate,
    greeting,
    firstName: member ? getFirstName(member.full_name, member.email) : "",
    userInitials: member ? getInitials(member.full_name, member.email) : "",
    schoolName,
    schoolLogoUrl,
    schoolInitials: getInitials(
      schoolName,
      schoolQuery.school?.slug ?? session?.school.slug ?? "PD",
    ),
    dataScopeLabel: member ? formatDataScope(member.data_scope) : "",
    navItems: getVisibleRailItems(permissions),
    showImportData: canImportData(permissions),
  };
}
