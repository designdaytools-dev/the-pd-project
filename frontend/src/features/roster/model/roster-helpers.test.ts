import { describe, expect, it } from "vitest";
import {
  computeRosterSummary,
  getMemberInitials,
  normalizeRosterRows,
} from "./roster-helpers";

describe("roster-helpers", () => {
  it("normalizes raw roster members including extra attributes", () => {
    const rows = normalizeRosterRows([
      {
        id: "m-1",
        email: "jane@school.edu",
        full_name: "Jane Doe",
        role: "Teacher",
        division: "Upper School",
        department: "Math",
        supervisor_email: "chair@school.edu",
        is_active: true,
        extra_attributes: { "Employee ID": "E-101" },
      },
      {
        email: "inactive@school.edu",
        is_active: false,
      },
    ]);

    expect(rows).toHaveLength(2);
    expect(rows[0]).toMatchObject({
      id: "m-1",
      fullName: "Jane Doe",
      department: "Math",
      isActive: true,
      extraAttributes: { "Employee ID": "E-101" },
    });
    expect(rows[1]?.isActive).toBe(false);
    expect(rows[1]?.id).toBe("row-1");
  });

  it("computes live summary counts from normalized rows", () => {
    const rows = normalizeRosterRows([
      {
        id: "1",
        email: "a@school.edu",
        division: "Upper School",
        department: "Math",
        is_active: true,
      },
      {
        id: "2",
        email: "b@school.edu",
        division: "Upper School",
        department: "Science",
        is_active: true,
      },
      {
        id: "3",
        email: "c@school.edu",
        division: "Middle School",
        department: "Math",
        is_active: false,
      },
    ]);

    expect(computeRosterSummary(3, rows)).toEqual({
      totalStaff: 3,
      activeCount: 2,
      departmentCount: 2,
      divisionCount: 2,
    });
  });

  it("derives member initials with email fallback", () => {
    expect(getMemberInitials("James Wilson", "j@school.edu")).toBe("JW");
    expect(getMemberInitials("", "j@school.edu")).toBe("J@");
  });
});
