import { describe, expect, it } from "vitest";
import { getVisiblePageNumbers } from "./pagination";

describe("getVisiblePageNumbers", () => {
  it("handles empty, short, and windowed page counts", () => {
    expect(getVisiblePageNumbers(1, 0)).toEqual([]);
    expect(getVisiblePageNumbers(1, 3)).toEqual([1, 2, 3]);
    expect(getVisiblePageNumbers(1, 10)).toEqual([1, 2, 3, 4]);
    expect(getVisiblePageNumbers(5, 10)).toEqual([3, 4, 5, 6]);
    expect(getVisiblePageNumbers(10, 10)).toEqual([7, 8, 9, 10]);
  });
});
