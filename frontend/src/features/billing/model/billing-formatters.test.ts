import { describe, expect, it } from "vitest";
import {
  filterOpenInvoices,
  formatCurrencyCents,
  formatIsoDate,
  formatServicePeriod,
  getBillingStatusMeta,
  getInvoiceStatusMeta,
} from "./billing-formatters";
import type { SchoolInvoice } from "../types";

function makeInvoice(
  overrides: Partial<SchoolInvoice> & Pick<SchoolInvoice, "id" | "status">,
): SchoolInvoice {
  return {
    invoice_number: "PD-2026-0001",
    po_number: "PO-100",
    title: "Annual School License",
    period_start: "2026-08-01",
    period_end: "2027-07-31",
    line_items: [],
    amount_cents: 450000,
    currency: "USD",
    issued_date: "2026-08-01",
    due_date: "2026-08-31",
    payment_method: "",
    payment_reference: "",
    paid_at: null,
    ...overrides,
  };
}

describe("billing-formatters", () => {
  it("formats USD cents cleanly", () => {
    expect(formatCurrencyCents(0)).toBe("$0.00");
    expect(formatCurrencyCents(450000)).toBe("$4,500.00");
    expect(formatCurrencyCents(12550, "usd")).toBe("$125.50");
  });

  it("formats ISO dates in UTC without timezone day-shift", () => {
    expect(formatIsoDate("2026-08-31")).toBe("Aug 31, 2026");
    expect(formatIsoDate(null)).toBe("—");
    expect(formatIsoDate("")).toBe("—");
  });

  it("formats service periods for full, partial, and missing ranges", () => {
    expect(formatServicePeriod("2026-08-01", "2027-07-31")).toBe(
      "Aug 1, 2026 – Jul 31, 2027",
    );
    expect(formatServicePeriod("2026-08-01", null)).toBe("From Aug 1, 2026");
    expect(formatServicePeriod(null, "2027-07-31")).toBe("Through Jul 31, 2027");
    expect(formatServicePeriod(null, null)).toBe("—");
  });

  it("maps account and invoice statuses to labels and semantic tones", () => {
    expect(getBillingStatusMeta("ACTIVE")).toMatchObject({
      label: "Active",
      tone: "success",
    });
    expect(getBillingStatusMeta("PAST_DUE")).toMatchObject({
      label: "Past Due",
      tone: "warning",
    });
    expect(getBillingStatusMeta("READ_ONLY")).toMatchObject({
      label: "Read-Only",
      tone: "info",
    });
    expect(getBillingStatusMeta("SUSPENDED")).toMatchObject({
      label: "Suspended",
      tone: "destructive",
    });
    expect(getInvoiceStatusMeta("SENT")).toEqual({
      label: "Open",
      tone: "info",
    });
    expect(getInvoiceStatusMeta("OVERDUE")).toEqual({
      label: "Overdue",
      tone: "destructive",
    });
  });

  it("filters open invoices to SENT and OVERDUE only", () => {
    const invoices: SchoolInvoice[] = [
      makeInvoice({ id: "1", status: "SENT" }),
      makeInvoice({ id: "2", status: "PAID" }),
      makeInvoice({ id: "3", status: "OVERDUE" }),
      makeInvoice({ id: "4", status: "VOID" }),
    ];
    expect(filterOpenInvoices(invoices).map((i) => i.id)).toEqual(["1", "3"]);
  });
});
