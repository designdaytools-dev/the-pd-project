export interface RosterMemberRow {
  id: string;
  email: string;
  fullName: string;
  role: string;
  division: string;
  department: string;
  supervisorEmail: string;
  isActive: boolean;
  extraAttributes: Record<string, string>;
}

export interface RosterSummaryStats {
  totalStaff: number;
  activeCount: number;
  departmentCount: number;
  divisionCount: number;
}

function asString(value: unknown): string {
  if (typeof value === "string") return value;
  if (typeof value === "number") return String(value);
  return "";
}

export function normalizeRosterRows(
  rawMembers: Record<string, unknown>[],
): RosterMemberRow[] {
  return rawMembers.map((raw, idx) => {
    const rawExtra = raw.extra_attributes;
    const extraAttributes: Record<string, string> = {};
    if (rawExtra && typeof rawExtra === "object" && !Array.isArray(rawExtra)) {
      for (const [key, val] of Object.entries(
        rawExtra as Record<string, unknown>,
      )) {
        extraAttributes[key] = asString(val);
      }
    }

    return {
      id: asString(raw.id) || `row-${idx}`,
      email: asString(raw.email),
      fullName: asString(raw.full_name),
      role: asString(raw.role),
      division: asString(raw.division),
      department: asString(raw.department),
      supervisorEmail: asString(raw.supervisor_email),
      isActive: raw.is_active !== false,
      extraAttributes,
    };
  });
}

export function computeRosterSummary(
  total: number,
  rows: RosterMemberRow[],
): RosterSummaryStats {
  const departments = new Set<string>();
  const divisions = new Set<string>();
  let activeCount = 0;

  for (const row of rows) {
    if (row.isActive) activeCount += 1;
    if (row.department) departments.add(row.department);
    if (row.division) divisions.add(row.division);
  }

  return {
    totalStaff: total,
    activeCount,
    departmentCount: departments.size,
    divisionCount: divisions.size,
  };
}

export function getMemberInitials(fullName: string, email: string): string {
  const words = fullName.trim().split(/\s+/).filter(Boolean);
  if (words.length >= 2) {
    return `${words[0][0]}${words[words.length - 1][0]}`.toUpperCase();
  }
  if (words.length === 1) {
    return words[0].slice(0, 2).toUpperCase();
  }
  return (email.trim().slice(0, 2) || "?").toUpperCase();
}
