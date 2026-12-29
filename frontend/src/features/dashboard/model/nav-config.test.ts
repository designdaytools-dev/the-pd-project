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
      "settings",
    ]);

    const adminSection = getFilteredNavSections(adminPerms).find(
      (s) => s.id === "admin",
    );
    expect(adminSection?.groups.map((g) => g.title)).toEqual([
      "Staff & Access",
      "Governance",
    ]);
    expect(
      adminSection?.groups.flatMap((g) => g.items.map((i) => i.id)),
    ).toEqual(["admin-roster", "admin-access-codes", "admin-roles"]);

    const settingsSection = getFilteredNavSections(adminPerms).find(
      (s) => s.id === "settings",
    );
    expect(settingsSection?.groups.map((g) => g.title)).toEqual([
      "School Configuration",
    ]);
    expect(
      settingsSection?.groups.flatMap((g) => g.items.map((i) => i.id)),
    ).toEqual([
      "settings-general",
      "settings-organization",
      "settings-terms",
      "settings-billing",
    ]);
  });

  it("hides settings rail when admin_setup permission is absent", () => {
    const perms = {
      manage_roster: true,
      admin_setup: false,
    };
    expect(getVisibleRailItems(perms).map((i) => i.id)).toEqual([
      "home",
      "import",
      "admin",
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
    expect(resolveActiveNavFromPath("/dashboard/admin/settings", perms)).toEqual({
      sectionId: "settings",
      subItemId: "settings-general",
    });
    expect(resolveActiveNavFromPath("/dashboard/admin/organization", perms)).toEqual({
      sectionId: "settings",
      subItemId: "settings-organization",
    });
    expect(resolveActiveNavFromPath("/dashboard/admin/terms", perms)).toEqual({
      sectionId: "settings",
      subItemId: "settings-terms",
    });
    expect(resolveActiveNavFromPath("/dashboard/admin/billing", perms)).toEqual({
      sectionId: "settings",
      subItemId: "settings-billing",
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
