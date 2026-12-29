export type DashboardNavId =
  | "home"
  | "insights"
  | "goals"
  | "import"
  | "admin"
  | "settings";

export interface DashboardNavItem {
  id: DashboardNavId;
  label: string;
  href: string;
}

export type SidebarSubIcon =
  | "home"
  | "user"
  | "users"
  | "building"
  | "trending"
  | "course"
  | "sliders"
  | "message"
  | "peer"
  | "target"
  | "calendar"
  | "upload"
  | "key"
  | "shield"
  | "settings"
  | "receipt";

export interface SidebarSubItem {
  id: string;
  label: string;
  href: string;
  icon: SidebarSubIcon;
}

export interface SidebarSectionGroup {
  title: string;
  items: SidebarSubItem[];
}

export type TrendTab = "teachers" | "courses";

export interface AttentionItem {
  id: string;
  title: string;
  subtitle: string;
  count: number;
  icon: "review" | "checkin";
  href: string;
}

export interface TrendRow {
  id: "increased" | "decreased" | "unchanged";
  title: string;
  subtitle: string;
  count: number;
}

export interface PdStatusRow {
  id: "in_progress" | "awaiting_review" | "completed" | "no_goal";
  label: string;
  count: number;
  indicatorClass: string;
}

export interface CalendarEventItem {
  id: string;
  month: string;
  day: string;
  title: string;
  subtitle: string;
  href: string;
}
