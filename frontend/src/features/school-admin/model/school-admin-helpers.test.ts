import { describe, expect, it } from "vitest";
import {
  formatAccessCodesCsv,
  parseDomainList,
} from "./school-admin-helpers";

describe("school-admin-helpers", () => {
  it("formats generated access codes into CSV with proper escaping", () => {
    const csv = formatAccessCodesCsv([
      {
        id: "1",
        member_id: "m1",
        member_name: 'Jane "J" Doe',
        member_email: "jane@school.edu",
        code: "ABCD-EFGH",
        expires_at: "2026-12-28T00:00:00Z",
      },
    ]);
    expect(csv).toContain("Name,Email,Access Code,Expires At");
    expect(csv).toContain('"Jane ""J"" Doe","jane@school.edu","ABCD-EFGH"');
  });

  it("normalizes and deduplicates email domain strings", () => {
    expect(parseDomainList(" @School.EDU, staff.school.edu , school.edu ")).toEqual(
      ["school.edu", "staff.school.edu"],
    );
  });
});
