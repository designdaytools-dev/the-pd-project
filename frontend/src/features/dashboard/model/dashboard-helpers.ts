import type {
  AttentionItem,
  DashboardNavId,
  DashboardNavItem,
  PdStatusRow,
  SidebarSectionGroup,
  TrendRow,
  TrendTab,
} from "../types";

export type TimeOfDayGreeting =
  | "Good Morning"
  | "Good Afternoon"
  | "Good Evening";

export function getTimeOfDayGreeting(hour: number): TimeOfDayGreeting {
  if (hour < 12) return "Good Morning";
  if (hour < 18) return "Good Afternoon";
  return "Good Evening";
}

export function getFirstName(
  fullName: string | null | undefined,
  email: string,
): string {
  const trimmed = fullName?.trim();
  if (trimmed) {
    return trimmed.split(/\s+/)[0] ?? trimmed;
  }
  const emailPrefix = email.split("@")[0]?.trim();
  return emailPrefix || "there";
}

export function getInitials(
  name: string | null | undefined,
  fallback: string,
): string {
  const words = name?.trim().split(/\s+/).filter(Boolean) ?? [];
  if (words.length >= 2) {
    return `${words[0][0]}${words[words.length - 1][0]}`.toUpperCase();
  }
  if (words.length === 1) {
    return words[0].slice(0, 2).toUpperCase();
  }
  const cleanFallback = fallback.trim();
  return cleanFallback ? cleanFallback.slice(0, 2).toUpperCase() : "?";
}

export function canImportData(
  modulePermissions: Record<string, boolean> | undefined,
): boolean {
  return Boolean(
    modulePermissions?.manage_roster || modulePermissions?.import_surveys,
  );
}

export function canAccessAdmin(
  modulePermissions: Record<string, boolean> | undefined,
): boolean {
  return Boolean(
    modulePermissions?.manage_roster ||
      modulePermissions?.manage_access_codes ||
      modulePermissions?.manage_roles ||
      modulePermissions?.admin_setup,
  );
}

export function getVisibleNavItems(
  modulePermissions: Record<string, boolean> | undefined,
): DashboardNavItem[] {
  const items: DashboardNavItem[] = [
    { id: "home", label: "Dashboard", href: "/dashboard" },
  ];
  if (modulePermissions?.insights) {
    items.push({ id: "insights", label: "Insights", href: "/dashboard#insights" });
  }
  if (modulePermissions?.goals) {
    items.push({ id: "goals", label: "Goals", href: "/dashboard#goals" });
  }
  if (canImportData(modulePermissions)) {
    items.push({ id: "import", label: "Import Data", href: "/dashboard#import" });
  }
  if (canAccessAdmin(modulePermissions)) {
    items.push({ id: "admin", label: "School Admin", href: "/dashboard#admin" });
  }
  return items;
}

const DATA_SCOPE_LABELS: Record<string, string> = {
  SCHOOL: "School-wide",
  DIVISION: "Division",
  DEPARTMENT: "Department",
  SUPERVISEES: "Direct reports",
  OWN: "Personal",
};

export function formatDataScope(dataScope: string): string {
  return DATA_SCOPE_LABELS[dataScope.toUpperCase()] ?? dataScope;
}

export function getEmptyAttentionItems(): AttentionItem[] {
  return [
    {
      id: "pd-review",
      title: "PD awaiting review",
      subtitle: "Submitted by teachers",
      count: 0,
      icon: "review",
      href: "/dashboard#goals",
    },
    {
      id: "goal-checkins",
      title: "Upcoming goal check-ins",
      subtitle: "Within the next 7 days",
      count: 0,
      icon: "checkin",
      href: "/dashboard#goals",
    },
  ];
}

export function getEmptyTrendRows(tab: TrendTab): TrendRow[] {
  const subject = tab === "teachers" ? "Teachers" : "Courses";
  return [
    {
      id: "increased",
      title: `${subject} with increased scores`,
      subtitle: "No survey data imported yet",
      count: 0,
    },
    {
      id: "decreased",
      title: `${subject} with decreased scores`,
      subtitle: "No survey data imported yet",
      count: 0,
    },
    {
      id: "unchanged",
      title: `${subject} with unchanged scores`,
      subtitle: "No survey data imported yet",
      count: 0,
    },
  ];
}

export function getEmptyPdStatusRows(): PdStatusRow[] {
  return [
    {
      id: "in_progress",
      label: "In Progress",
      count: 0,
      indicatorClass: "bg-primary",
    },
    {
      id: "awaiting_review",
      label: "Awaiting Review",
      count: 0,
      indicatorClass: "bg-chart-2",
    },
    {
      id: "completed",
      label: "Completed",
      count: 0,
      indicatorClass: "bg-chart-3",
    },
    {
      id: "no_goal",
      label: "No Goal Established",
      count: 0,
      indicatorClass: "bg-card border border-border",
    },
  ];
}

const SIDEBAR_CONFIG: Record<
  DashboardNavId,
  { heading: string; groups: SidebarSectionGroup[] }
> = {
  home: {
    heading: "Dashboard",
    groups: [
      {
        title: "Overview",
        items: [
          { id: "overview", label: "School Summary", href: "/dashboard", icon: "home" },
          { id: "my-dev", label: "My Development", href: "/dashboard#overview", icon: "target" },
          { id: "calendar", label: "Coming Up", href: "/dashboard#goals", icon: "calendar" },
        ],
      },
    ],
  },
  insights: {
    heading: "Insights",
    groups: [
      {
        title: "Snapshots",
        items: [
          { id: "individual", label: "Individual", href: "/dashboard#insights", icon: "user" },
          { id: "department", label: "Department", href: "/dashboard#insights", icon: "users" },
          { id: "division", label: "Upper School", href: "/dashboard#insights", icon: "building" },
        ],
      },
      {
        title: "Trends & Comparison",
        items: [
          { id: "teacher-trends", label: "Teacher Trends", href: "/dashboard#insights", icon: "trending" },
          { id: "course-trends", label: "Course Trends", href: "/dashboard#insights", icon: "course" },
          { id: "custom-trends", label: "Custom Trends", href: "/dashboard#insights", icon: "sliders" },
        ],
      },
      {
        title: "Feedbacks",
        items: [
          { id: "students-feedback", label: "Students Feedback", href: "/dashboard#insights", icon: "message" },
          { id: "peer-feedback", label: "Peer Feedback", href: "/dashboard#insights", icon: "peer" },
        ],
      },
    ],
  },
  goals: {
    heading: "Goals",
    groups: [
      {
        title: "Professional Development",
        items: [
          { id: "my-goals", label: "My Goals", href: "/dashboard#goals", icon: "target" },
          { id: "all-goals", label: "All PD Goals", href: "/dashboard#goals", icon: "users" },
          { id: "pd-calendar", label: "Calendar", href: "/dashboard#goals", icon: "calendar" },
        ],
      },
    ],
  },
    import: {
      heading: "Import Data",
      groups: [
        {
          title: "Data Management",
          items: [
            { id: "survey-import", label: "Survey Datasets", href: "/dashboard#import", icon: "upload" },
            { id: "roster-import", label: "Staff Roster", href: "/dashboard#import", icon: "users" },
          ],
        },
      ],
    },
    admin: {
      heading: "School Admin",
      groups: [],
    },
    settings: {
      heading: "Settings",
      groups: [],
    },
};

export function getSidebarSection(
  activeNavId: DashboardNavId,
  modulePermissions: Record<string, boolean> | undefined = undefined,
): {
  heading: string;
  groups: SidebarSectionGroup[];
} {
  if (activeNavId === "home") {
    const overviewItems: SidebarSectionGroup["items"] = [];
    if (modulePermissions?.insights) {
      overviewItems.push({
        id: "overview",
        label: "School Summary",
        href: "/dashboard",
        icon: "home",
      });
    }
    if (modulePermissions?.goals) {
      overviewItems.push({
        id: "my-dev",
        label: "My Development",
        href: "/dashboard#overview",
        icon: "target",
      });
    }
    if (modulePermissions?.manage_roster) {
      overviewItems.push({
        id: "roster",
        label: "Staff Roster",
        href: "/dashboard#roster",
        icon: "users",
      });
    }
    if (overviewItems.length === 0) {
      overviewItems.push({
        id: "overview",
        label: "Overview",
        href: "/dashboard",
        icon: "home",
      });
    }
    return {
      heading: "Dashboard",
      groups: [{ title: "Overview", items: overviewItems }],
    };
  }

  if (activeNavId === "import") {
    const importItems: SidebarSectionGroup["items"] = [];
    if (modulePermissions?.manage_roster) {
      importItems.push({
        id: "import-roster",
        label: "Staff Roster CSV",
        href: "/dashboard#import",
        icon: "upload",
      });
    }
    if (modulePermissions?.import_surveys) {
      importItems.push({
        id: "import-surveys",
        label: "Survey Datasets",
        href: "/dashboard#import-surveys",
        icon: "upload",
      });
    }
    return {
      heading: "Import Data",
      groups:
        importItems.length > 0
          ? [{ title: "Data Management", items: importItems }]
          : [],
    };
  }

  if (activeNavId === "admin") {
    const staffItems: SidebarSectionGroup["items"] = [];
    if (modulePermissions?.manage_roster) {
      staffItems.push({
        id: "admin-roster",
        label: "Staff Directory",
        href: "/dashboard#admin-roster",
        icon: "users",
      });
    }
    if (modulePermissions?.manage_access_codes) {
      staffItems.push({
        id: "admin-access-codes",
        label: "Backup Access Codes",
        href: "/dashboard#admin-access-codes",
        icon: "key",
      });
    }

    const governanceItems: SidebarSectionGroup["items"] = [];
    if (modulePermissions?.manage_roles) {
      governanceItems.push({
        id: "admin-roles",
        label: "Roles & Permissions",
        href: "/dashboard#admin-roles",
        icon: "shield",
      });
    }
    if (modulePermissions?.admin_setup) {
      governanceItems.push({
        id: "admin-setup",
        label: "School Setup",
        href: "/dashboard#admin-setup",
        icon: "settings",
      });
    }

    const groups: SidebarSectionGroup[] = [];
    if (staffItems.length > 0) {
      groups.push({ title: "Staff & Access", items: staffItems });
    }
    if (governanceItems.length > 0) {
      groups.push({ title: "Governance & Setup", items: governanceItems });
    }
    return { heading: "School Admin", groups };
  }

  return SIDEBAR_CONFIG[activeNavId];
}

export function filterSidebarGroups(
  groups: SidebarSectionGroup[],
  query: string,
): SidebarSectionGroup[] {
  const normalized = query.trim().toLowerCase();
  if (!normalized) return groups;
  return groups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) =>
        item.label.toLowerCase().includes(normalized),
      ),
    }))
    .filter((group) => group.items.length > 0);
}
