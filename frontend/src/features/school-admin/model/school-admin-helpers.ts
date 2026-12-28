import type { GeneratedAccessCodeItem } from "../api/school-admin-api";

export const DATA_SCOPE_OPTIONS = [
  { value: "OWN", label: "Own Data Only" },
  { value: "DEPARTMENT", label: "Department" },
  { value: "DIVISION", label: "Division" },
  { value: "SCHOOL", label: "Entire School" },
] as const;

export const MODULE_PERMISSION_META: {
  key: string;
  label: string;
  group: "Modules" | "Administration";
}[] = [
  { key: "insights", label: "Insights & Analytics", group: "Modules" },
  { key: "takeaways", label: "Takeaways & Reflections", group: "Modules" },
  { key: "support_feedback", label: "Support & Feedback", group: "Modules" },
  { key: "goals", label: "Goal Planner", group: "Modules" },
  { key: "pd_log", label: "PD Activity Log", group: "Modules" },
  { key: "observations", label: "Classroom Observations", group: "Modules" },
  { key: "peer_feedback", label: "Peer & 360 Feedback", group: "Modules" },
  { key: "raw_responses", label: "Raw Responses Explorer", group: "Modules" },
  { key: "export_csv", label: "Export CSV Data", group: "Modules" },
  { key: "manage_roster", label: "Manage Staff Roster", group: "Administration" },
  {
    key: "manage_access_codes",
    label: "Generate Backup Access Codes",
    group: "Administration",
  },
  { key: "manage_roles", label: "Manage Roles & Permissions", group: "Administration" },
  { key: "import_surveys", label: "Import Survey Datasets", group: "Administration" },
  { key: "admin_setup", label: "School Setup & Branding", group: "Administration" },
];

export function formatAccessCodesCsv(codes: GeneratedAccessCodeItem[]): string {
  const escape = (val: string) => `"${val.replaceAll('"', '""')}"`;
  const header = "Name,Email,Access Code,Expires At";
  const rows = codes.map((item) =>
    [
      escape(item.member_name || ""),
      escape(item.member_email),
      escape(item.code),
      escape(item.expires_at),
    ].join(","),
  );
  return [header, ...rows].join("\n");
}

export function parseDomainList(input: string): string[] {
  const seen = new Set<string>();
  const domains: string[] = [];
  for (const part of input.split(",")) {
    const cleaned = part.trim().toLowerCase().replace(/^@+/, "");
    if (cleaned && !seen.has(cleaned)) {
      seen.add(cleaned);
      domains.push(cleaned);
    }
  }
  return domains;
}
