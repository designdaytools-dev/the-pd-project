import { describe, expect, it } from "vitest";
import {
  canImportData,
  filterSidebarGroups,
  formatDataScope,
  getEmptyAttentionItems,
  getEmptyPdStatusRows,
  getEmptyTrendRows,
  getFirstName,
  getInitials,
  getSidebarSection,
  getTimeOfDayGreeting,
  getVisibleNavItems,
} from "./dashboard-helpers";

describe("getTimeOfDayGreeting", () => {
  it("returns morning, afternoon, and evening by hour", () => {
    expect(getTimeOfDayGreeting(0)).toBe("Good Morning");
    expect(getTimeOfDayGreeting(11)).toBe("Good Morning");
    expect(getTimeOfDayGreeting(12)).toBe("Good Afternoon");
    expect(getTimeOfDayGreeting(17)).toBe("Good Afternoon");
    expect(getTimeOfDayGreeting(18)).toBe("Good Evening");
    expect(getTimeOfDayGreeting(23)).toBe("Good Evening");
  });
});

describe("getFirstName and getInitials", () => {
  it("extracts first name and falls back to email prefix", () => {
    expect(getFirstName("Riley Jordan", "riley@school.org")).toBe("Riley");
    expect(getFirstName("  ", "riley@school.org")).toBe("riley");
    expect(getFirstName(null, "")).toBe("there");
  });

  it("extracts two-letter initials with fallback", () => {
    expect(getInitials("Riley Jordan", "riley@school.org")).toBe("RJ");
    expect(getInitials("Crystal Springs Uplands School", "csus")).toBe("CS");
    expect(getInitials("Riley", "riley@school.org")).toBe("RI");
    expect(getInitials("", "csus")).toBe("CS");
  });
});

describe("permission-gated navigation and import visibility", () => {
  it("always includes home and gates insights, goals, and import", () => {
    expect(getVisibleNavItems(undefined).map((i) => i.id)).toEqual(["home"]);
    expect(
      getVisibleNavItems({ insights: true, goals: false }).map((i) => i.id),
    ).toEqual(["home", "insights"]);
    expect(
      getVisibleNavItems({
        insights: true,
        goals: true,
        manage_roster: true,
      }).map((i) => i.id),
    ).toEqual(["home", "insights", "goals", "import", "admin"]);
    expect(
      getVisibleNavItems({
        insights: false,
        goals: false,
        manage_roster: true,
      }).map((i) => i.id),
    ).toEqual(["home", "import", "admin"]);
    expect(canImportData({ import_surveys: true })).toBe(true);
    expect(canImportData({ manage_roster: false, import_surveys: false })).toBe(
      false,
    );
  });
});

describe("formatDataScope and empty-state helpers", () => {
  it("formats known scopes and preserves unknown scopes", () => {
    expect(formatDataScope("SCHOOL")).toBe("School-wide");
    expect(formatDataScope("OWN")).toBe("Personal");
    expect(formatDataScope("CUSTOM")).toBe("CUSTOM");
  });

  it("returns zero-count structured empty states", () => {
    expect(getEmptyAttentionItems().every((item) => item.count === 0)).toBe(
      true,
    );
    expect(getEmptyTrendRows("teachers")[0]?.title).toBe(
      "Teachers with increased scores",
    );
    expect(getEmptyTrendRows("courses")[0]?.title).toBe(
      "Courses with increased scores",
    );
    expect(getEmptyPdStatusRows()).toHaveLength(4);
    expect(getEmptyPdStatusRows().every((row) => row.count === 0)).toBe(true);
  });

  it("returns grouped sidebar items and filters by search query", () => {
    const insights = getSidebarSection("insights");
    expect(insights.heading).toBe("Insights");
    expect(insights.groups.map((g) => g.title)).toEqual([
      "Snapshots",
      "Trends & Comparison",
      "Feedbacks",
    ]);

    const filtered = filterSidebarGroups(insights.groups, "peer");
    expect(filtered).toHaveLength(1);
    expect(filtered[0]?.items.map((i) => i.id)).toEqual(["peer-feedback"]);

    expect(filterSidebarGroups(insights.groups, "   ")).toEqual(
      insights.groups,
    );
  });
});
