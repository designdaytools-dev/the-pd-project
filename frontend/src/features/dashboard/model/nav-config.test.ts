import { describe, expect, it } from "vitest";
import {
  getFilteredNavSections,
  getVisibleRailItems,
  resolveActiveNavFromPath,
} from "./nav-config";

describe("nav-config", () => {
  it("filters rail sections and sub-items from module_permissions", () => {
    const adminPerms = {
      insights: false,
      goals: false,
      manage_roster: true,
      manage_access_codes: true,
      manage_roles: true,
      admin_setup: true,
    };
    expect(getVisibleRailItems(adminPerms).map((i) => i.id)).toEqual([
      "home",
      "import",
      "admin",
    ]);

    const adminSection = getFilteredNavSections(adminPerms).find(
      (s) => s.id === "admin",
    );
    expect(adminSection?.groups.map((g) => g.title)).toEqual([
      "Staff & Access",
      "Governance & Setup",
    ]);
    expect(
      adminSection?.groups.flatMap((g) => g.items.map((i) => i.id)),
    ).toEqual([
      "admin-roster",
      "admin-access-codes",
      "admin-roles",
      "admin-setup",
    ]);
  });

  it("resolves active section and sub-item from URL pathname", () => {
    const perms = {
      manage_roster: true,
      manage_access_codes: true,
      manage_roles: true,
      admin_setup: true,
    };
    expect(resolveActiveNavFromPath("/dashboard/admin/access-codes", perms)).toEqual({
      sectionId: "admin",
      subItemId: "admin-access-codes",
    });
    expect(resolveActiveNavFromPath("/dashboard/import/roster", perms)).toEqual({
      sectionId: "import",
      subItemId: "import-roster",
    });
    expect(resolveActiveNavFromPath("/dashboard", perms)).toEqual({
      sectionId: "home",
      subItemId: "overview",
    });
  });
});
