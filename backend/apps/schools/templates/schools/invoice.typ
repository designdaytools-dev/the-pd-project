#let data = json(bytes(sys.inputs.payload))

#set document(
  title: "Invoice " + data.invoice.invoice_number,
  author: data.issuer.company_name,
)

#set page(
  paper: "us-letter",
  margin: (top: 0.75in, bottom: 0.85in, left: 0.75in, right: 0.75in),
  footer: context [
    #line(length: 100%, stroke: 0.5pt + rgb("#e2e8f0"))
    #v(6pt)
    #grid(
      columns: (1fr, auto),
      align: (left, right),
      text(size: 8.5pt, fill: rgb("#64748b"))[#data.issuer.footer_note],
      text(size: 8.5pt, fill: rgb("#94a3b8"))[
        #data.invoice.invoice_number · Page #counter(page).display("1 of 1", both: true)
      ],
    )
  ],
)

#set text(
  size: 9.5pt,
  fill: rgb("#0f172a"),
)

#let status-style(code) = {
  if code == "PAID" {
    (bg: rgb("#dcfce7"), fg: rgb("#166534"), border: rgb("#86efac"))
  } else if code == "OVERDUE" {
    (bg: rgb("#ffe4e6"), fg: rgb("#9f1239"), border: rgb("#fda4af"))
  } else if code == "SENT" {
    (bg: rgb("#dbeafe"), fg: rgb("#1e40af"), border: rgb("#93c5fd"))
  } else if code == "VOID" {
    (bg: rgb("#f1f5f9"), fg: rgb("#475569"), border: rgb("#cbd5e1"))
  } else {
    (bg: rgb("#fef3c7"), fg: rgb("#92400e"), border: rgb("#fcd34d"))
  }
}

#let pill = status-style(data.invoice.status_code)

// Header: Brand / Logo + Invoice Title & Status Pill
#grid(
  columns: (1fr, auto),
  gutter: 16pt,
  align: (left + top, right + top),
  [
    #if data.issuer.logo_filename != "" [
      #image(data.issuer.logo_filename, height: 34pt)
      #v(4pt)
    ]
    #text(size: 16pt, weight: "bold", fill: rgb("#0f172a"))[#data.issuer.company_name]
    #if data.issuer.mailing_address != "" [
      #v(3pt)
      #text(size: 8.5pt, fill: rgb("#475569"))[#data.issuer.mailing_address]
    ]
    #if data.issuer.contact_line != "" [
      #v(2pt)
      #text(size: 8.5pt, fill: rgb("#475569"))[#data.issuer.contact_line]
    ]
  ],
  [
    #text(size: 22pt, weight: "bold", tracking: 0.5pt, fill: rgb("#0f172a"))[INVOICE]
    #v(4pt)
    #text(size: 10.5pt, weight: "semibold", fill: rgb("#334155"))[#data.invoice.invoice_number]
    #v(6pt)
    #box(
      fill: pill.bg,
      stroke: 0.75pt + pill.border,
      inset: (x: 10pt, y: 4pt),
      radius: 99pt,
      text(size: 8.5pt, weight: "bold", tracking: 0.4pt, fill: pill.fg)[#data.invoice.status_label],
    )
  ],
)

#v(16pt)
#line(length: 100%, stroke: 0.75pt + rgb("#e2e8f0"))
#v(14pt)

// Bill To & Summary Metadata Grid
#grid(
  columns: (1.1fr, 1fr),
  gutter: 24pt,
  [
    #text(size: 8pt, weight: "bold", tracking: 0.6pt, fill: rgb("#64748b"))[BILLED TO]
    #v(4pt)
    #text(size: 11.5pt, weight: "bold", fill: rgb("#0f172a"))[#data.school.name]
    #v(2pt)
    #text(size: 9pt, fill: rgb("#475569"))[Plan: #data.school.plan_name]
    #if data.school.billing_contact_email != "" [
      #v(2pt)
      #text(size: 9pt, fill: rgb("#475569"))[#data.school.billing_contact_email]
    ]
    #v(8pt)
    #text(size: 9.5pt, weight: "semibold", fill: rgb("#1e293b"))[#data.invoice.title]
  ],
  [
    #box(
      width: 100%,
      fill: rgb("#f8fafc"),
      stroke: 0.5pt + rgb("#e2e8f0"),
      radius: 6pt,
      inset: 10pt,
      grid(
        columns: (1fr, auto),
        row-gutter: 6pt,
        align: (left, right),
        text(size: 8.5pt, fill: rgb("#64748b"))[Invoice Number],
        text(size: 8.5pt, weight: "semibold")[#data.invoice.invoice_number],
        text(size: 8.5pt, fill: rgb("#64748b"))[PO Number],
        text(size: 8.5pt, weight: "semibold")[#data.invoice.po_number],
        text(size: 8.5pt, fill: rgb("#64748b"))[Issue Date],
        text(size: 8.5pt)[#data.invoice.issued_date],
        text(size: 8.5pt, fill: rgb("#64748b"))[Due Date],
        text(size: 8.5pt, weight: "semibold")[#data.invoice.due_date],
        ..if data.invoice.period_display != "" {
          (
            text(size: 8.5pt, fill: rgb("#64748b"))[Service Period],
            text(size: 8.5pt)[#data.invoice.period_display],
          )
        } else { () },
        ..if data.invoice.paid_display != "" {
          (
            text(size: 8.5pt, fill: rgb("#166534"))[Paid On],
            text(size: 8.5pt, weight: "semibold", fill: rgb("#166534"))[#data.invoice.paid_display],
          )
        } else { () },
      ),
    )
  ],
)

#v(18pt)

// Itemized Line Items Table
#table(
  columns: (1fr, 52pt, 92pt, 96pt),
  align: (left, right, right, right),
  stroke: none,
  inset: (x: 8pt, y: 8pt),
  fill: (_, row) => if row == 0 { rgb("#f1f5f9") } else { none },
  table.header(
    text(size: 8pt, weight: "bold", tracking: 0.5pt, fill: rgb("#475569"))[DESCRIPTION],
    text(size: 8pt, weight: "bold", tracking: 0.5pt, fill: rgb("#475569"))[QTY],
    text(size: 8pt, weight: "bold", tracking: 0.5pt, fill: rgb("#475569"))[UNIT PRICE],
    text(size: 8pt, weight: "bold", tracking: 0.5pt, fill: rgb("#475569"))[AMOUNT],
  ),
  ..for item in data.invoice.items {
    (
      [#text(weight: "medium")[#item.description]],
      [#item.quantity],
      [#item.unit_price_formatted],
      [#text(weight: "semibold")[#item.line_total_formatted]],
      table.hline(stroke: 0.5pt + rgb("#e2e8f0")),
    )
  }
)

#v(10pt)

// Totals Block
#align(right)[
  #box(
    width: 240pt,
    grid(
      columns: (1fr, auto),
      row-gutter: 7pt,
      align: (left, right),
      text(size: 9pt, fill: rgb("#475569"))[Subtotal (#data.invoice.currency)],
      text(size: 9pt)[#data.invoice.total_formatted],
      grid.hline(stroke: 0.5pt + rgb("#cbd5e1")),
      text(size: 9.5pt, weight: "semibold")[Total],
      text(size: 9.5pt, weight: "semibold")[#data.invoice.total_formatted],
      text(size: 11pt, weight: "bold", fill: rgb("#0f172a"))[Amount Due],
      text(size: 11pt, weight: "bold", fill: rgb("#0f172a"))[#data.invoice.amount_due_formatted],
    ),
  )
]

#if data.invoice.notes != "" [
  #v(14pt)
  #box(
    width: 100%,
    inset: 10pt,
    radius: 6pt,
    stroke: 0.5pt + rgb("#e2e8f0"),
    [
      #text(size: 8pt, weight: "bold", tracking: 0.5pt, fill: rgb("#64748b"))[NOTES]
      #v(3pt)
      #text(size: 9pt, fill: rgb("#334155"))[#data.invoice.notes]
    ],
  )
]

#v(18pt)

// Check / ACH Remittance Instructions Box
#box(
  width: 100%,
  fill: rgb("#f8fafc"),
  stroke: 0.75pt + rgb("#cbd5e1"),
  radius: 6pt,
  inset: 12pt,
  [
    #text(size: 8.5pt, weight: "bold", tracking: 0.5pt, fill: rgb("#1e293b"))[
      CHECK / ACH REMITTANCE INSTRUCTIONS
    ]
    #v(5pt)
    #text(size: 9pt, fill: rgb("#334155"))[#data.issuer.remittance_instructions]
    #v(6pt)
    #text(size: 8.5pt, weight: "medium", fill: rgb("#475569"))[
      Please include Invoice #strong[#data.invoice.invoice_number] on your check memo or ACH addendum.
    ]
  ],
)
