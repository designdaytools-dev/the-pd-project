import type {
  DashboardNavId,
  DashboardNavItem,
  SidebarSectionGroup,
  SidebarSubIcon,
} from "../types";

export interface NavItemConfig {
  id: string;
  label: string;
  href: string;
  icon: SidebarSubIcon;
  /** Visible when user has at least one of these module_permissions (omit = always visible). */
  requiresAny?: readonly string[];
}

export interface NavGroupConfig {
  title: string;
  items: readonly NavItemConfig[];
}

export interface NavSectionConfig {
  id: DashboardNavId;
  label: string;
  href: string;
  /** Visible when user has at least one of these module_permissions (omit = always visible). */
  requiresAny?: readonly string[];
  groups: readonly NavGroupConfig[];
}

/**
 * Single source of truth for client navigation.
 * Add new modules here with their `href` and `requiresAny` permission key(s).
 */
export const NAV_SECTIONS: readonly NavSectionConfig[] = [
  {
    id: "home",
    label: "Dashboard",
    href: "/dashboard",
    groups: [
      {
        title: "Overview",
        items: [
          {
            id: "overview",
            label: "Overview",
            href: "/dashboard",
            icon: "home",
          },
          {
            id: "home-roster",
            label: "Staff Roster",
            href: "/dashboard/admin/roster",
            icon: "users",
            requiresAny: ["manage_roster"],
          },
        ],
      },
    ],
  },
  {
    id: "insights",
    label: "Insights",
    href: "/dashboard#insights",
    requiresAny: ["insights"],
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
          {
            id: "peer-feedback",
            label: "Peer Feedback",
            href: "/dashboard#insights",
            icon: "peer",
            requiresAny: ["peer_feedback"],
          },
        ],
      },
    ],
  },
  {
    id: "goals",
    label: "Goals",
    href: "/dashboard#goals",
    requiresAny: ["goals"],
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
  {
    id: "import",
    label: "Import Data",
    href: "/dashboard/import/roster",
    requiresAny: ["manage_roster", "import_surveys"],
    groups: [
      {
        title: "Data Management",
        items: [
          {
            id: "import-roster",
            label: "Staff Roster CSV",
            href: "/dashboard/import/roster",
            icon: "upload",
            requiresAny: ["manage_roster"],
          },
          {
            id: "import-surveys",
            label: "Survey Datasets",
            href: "/dashboard#import-surveys",
            icon: "upload",
            requiresAny: ["import_surveys"],
          },
        ],
      },
    ],
  },
  {
    id: "admin",
    label: "School Admin",
    href: "/dashboard/admin/roster",
    requiresAny: ["manage_roster", "manage_access_codes", "manage_roles"],
    groups: [
      {
        title: "Staff & Access",
        items: [
          {
            id: "admin-roster",
            label: "Staff Directory",
            href: "/dashboard/admin/roster",
            icon: "users",
            requiresAny: ["manage_roster"],
          },
          {
            id: "admin-access-codes",
            label: "Backup Access Codes",
            href: "/dashboard/admin/access-codes",
            icon: "key",
            requiresAny: ["manage_access_codes"],
          },
        ],
      },
      {
        title: "Governance",
        items: [
          {
            id: "admin-roles",
            label: "Roles & Permissions",
            href: "/dashboard/admin/roles",
            icon: "shield",
            requiresAny: ["manage_roles"],
          },
        ],
      },
    ],
  },
  {
    id: "settings",
    label: "Settings",
    href: "/dashboard/admin/settings",
    requiresAny: ["admin_setup"],
    groups: [
      {
        title: "School Configuration",
        items: [
          {
            id: "settings-general",
            label: "General Settings",
            href: "/dashboard/admin/settings",
            icon: "settings",
            requiresAny: ["admin_setup"],
          },
          {
            id: "settings-organization",
            label: "Organization",
            href: "/dashboard/admin/organization",
            icon: "building",
            requiresAny: ["admin_setup"],
          },
          {
            id: "settings-terms",
            label: "Academic Terms",
            href: "/dashboard/admin/terms",
            icon: "calendar",
            requiresAny: ["admin_setup"],
          },
          {
            id: "settings-billing",
            label: "Billing & Invoices",
            href: "/dashboard/admin/billing",
            icon: "receipt",
            requiresAny: ["admin_setup"],
          },
        ],
      },
    ],
  },
];

function hasAnyPermission(
  requiresAny: readonly string[] | undefined,
  permissions: Record<string, boolean> | undefined,
): boolean {
  if (!requiresAny || requiresAny.length === 0) return true;
  if (!permissions) return false;
  return requiresAny.some((key) => Boolean(permissions[key]));
}

export function getFilteredNavSections(
  permissions: Record<string, boolean> | undefined,
): {
  id: DashboardNavId;
  label: string;
  href: string;
  groups: SidebarSectionGroup[];
}[] {
  return NAV_SECTIONS.filter((section) =>
    hasAnyPermission(section.requiresAny, permissions),
  ).map((section) => {
    const groups: SidebarSectionGroup[] = section.groups
      .map((group) => ({
        title: group.title,
        items: group.items
          .filter((item) => hasAnyPermission(item.requiresAny, permissions))
          .map(({ id, label, href, icon }) => ({ id, label, href, icon })),
      }))
      .filter((group) => group.items.length > 0);

    const firstHref = groups[0]?.items[0]?.href ?? section.href;
    return {
      id: section.id,
      label: section.label,
      href: firstHref,
      groups,
    };
  });
}

export function getVisibleRailItems(
  permissions: Record<string, boolean> | undefined,
): DashboardNavItem[] {
  return getFilteredNavSections(permissions).map(({ id, label, href }) => ({
    id,
    label,
    href,
  }));
}

export function resolveActiveNavFromPath(
  pathname: string,
  permissions: Record<string, boolean> | undefined,
): { sectionId: DashboardNavId; subItemId: string } {
  const sections = getFilteredNavSections(permissions);
  for (const section of sections) {
    if (section.id === "home") continue;
    for (const group of section.groups) {
      for (const item of group.items) {
        if (!item.href.includes("#") && pathname === item.href) {
          return { sectionId: section.id, subItemId: item.id };
        }
      }
    }
  }
  return { sectionId: "home", subItemId: "overview" };
}
