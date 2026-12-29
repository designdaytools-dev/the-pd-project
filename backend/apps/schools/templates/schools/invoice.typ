#let data = json(bytes(sys.inputs.payload))

#set document(
  title: "Invoice " + data.invoice.invoice_number,
  author: data.issuer.company_name,
)

#set page(
  paper: "us-letter",
  margin: (top: 0.55in, bottom: 0.72in, left: 0.6in, right: 0.6in),
  background: place(
    top + left,
    rect(width: 100%, height: 5pt, fill: rgb("#4161b1")),
  ),
  footer-descent: 28%,
  footer: context [
    #line(length: 100%, stroke: 0.5pt + rgb("#e2e8f0"))
    #v(5pt)
    #grid(
      columns: (1fr, auto),
      gutter: 12pt,
      align: (left + top, right + top),
      text(size: 7.5pt, fill: rgb("#64748b"))[#data.issuer.footer_note],
      text(size: 7.5pt, fill: rgb("#94a3b8"))[
        #data.invoice.invoice_number · Page #counter(page).display("1 of 1", both: true)
      ],
    )
  ],
)

#set text(
  font: ("Inter", "Liberation Sans", "DejaVu Sans"),
  size: 8.75pt,
  fill: rgb("#0f172a"),
  number-type: "lining",
  number-width: "tabular",
)

#let status-style(code) = {
  if code == "PAID" {
    (bg: rgb("#e6f1eb"), fg: rgb("#13774b"), border: rgb("#a7d7bc"))
  } else if code == "OVERDUE" {
    (bg: rgb("#feecec"), fg: rgb("#c62828"), border: rgb("#f7b4b4"))
  } else if code == "SENT" {
    (bg: rgb("#eef2fb"), fg: rgb("#2c4687"), border: rgb("#c3d0ef"))
  } else if code == "VOID" {
    (bg: rgb("#f1f5f9"), fg: rgb("#475569"), border: rgb("#cbd5e1"))
  } else {
    (bg: rgb("#fff4d7"), fg: rgb("#866408"), border: rgb("#f2d586"))
  }
}

#let pill = status-style(data.invoice.status_code)
#let is-settled = data.invoice.status_code == "PAID" or data.invoice.status_code == "VOID"

// Top Header: Issuer Wordmark/Logo + Invoice Number & Status Pill
#grid(
  columns: (1fr, auto),
  gutter: 16pt,
  align: (left + top, right + top),
  [
    #if data.issuer.logo_filename != "" [
      #image(data.issuer.logo_filename, height: 28pt)
      #v(4pt)
    ]
    #text(size: 14.5pt, weight: "bold", tracking: -0.2pt, fill: rgb("#0f172a"))[
      #data.issuer.company_name
    ]
    #if data.issuer.address_inline != "" [
      #v(2pt)
      #text(size: 8pt, fill: rgb("#64748b"))[#data.issuer.address_inline]
    ]
    #if data.issuer.contact_line != "" [
      #v(1.5pt)
      #text(size: 8pt, fill: rgb("#64748b"))[#data.issuer.contact_line]
    ]
  ],
  [
    #text(size: 18pt, weight: "bold", tracking: 0.4pt, fill: rgb("#0f172a"))[INVOICE]
    #v(2pt)
    #text(size: 9.5pt, weight: "semibold", fill: rgb("#475569"))[#data.invoice.invoice_number]
    #v(5pt)
    #box(
      fill: pill.bg,
      stroke: 0.6pt + pill.border,
      inset: (x: 9pt, y: 3pt),
      radius: 99pt,
      text(size: 7.5pt, weight: "bold", tracking: 0.5pt, fill: pill.fg)[
        #data.invoice.status_label
      ],
    )
  ],
)

#v(12pt)

// Executive 3-Column Summary Strip (Billed To | Metadata | Amount Due Hero)
#box(
  width: 100%,
  fill: rgb("#f8fafc"),
  stroke: 0.6pt + rgb("#e2e8f0"),
  radius: 6pt,
  inset: 11pt,
  grid(
    columns: (0.95fr, 1.35fr, 0.95fr),
    gutter: 12pt,
    align: (left + top, left + top, right + top),
    [
      #text(size: 7pt, weight: "bold", tracking: 0.7pt, fill: rgb("#64748b"))[BILLED TO]
      #v(4pt)
      #text(size: 10.5pt, weight: "bold", fill: rgb("#0f172a"))[#data.school.name]
      #v(2pt)
      #text(size: 8.25pt, fill: rgb("#475569"))[#data.school.plan_name]
      #if data.school.billing_contact_email != "" [
        #v(2pt)
        #text(size: 8pt, fill: rgb("#64748b"))[#data.school.billing_contact_email]
      ]
    ],
    [
      #text(size: 7pt, weight: "bold", tracking: 0.7pt, fill: rgb("#64748b"))[INVOICE DETAILS]
      #v(4pt)
      #grid(
        columns: (auto, 1fr),
        column-gutter: 10pt,
        row-gutter: 3.5pt,
        align: (left, right),
        text(size: 8pt, fill: rgb("#64748b"))[PO Number],
        text(size: 8pt, weight: "semibold")[#data.invoice.po_number],
        text(size: 8pt, fill: rgb("#64748b"))[Issue Date],
        text(size: 8pt)[#data.invoice.issued_date],
        text(size: 8pt, fill: rgb("#64748b"))[Due Date],
        text(size: 8pt, weight: "semibold")[#data.invoice.due_date],
        ..if data.invoice.period_display != "" {
          (
            text(size: 8pt, fill: rgb("#64748b"))[Service Period],
            text(size: 8pt)[#data.invoice.period_display],
          )
        } else { () },
        ..if data.invoice.paid_display != "" {
          (
            text(size: 8pt, fill: rgb("#13774b"))[Paid On],
            text(size: 8pt, weight: "semibold", fill: rgb("#13774b"))[#data.invoice.paid_display],
          )
        } else { () },
      )
    ],
    [
      #box(
        width: 100%,
        fill: if is-settled { rgb("#e6f1eb") } else { rgb("#eef2fb") },
        stroke: 0.6pt + if is-settled { rgb("#a7d7bc") } else { rgb("#c3d0ef") },
        radius: 5pt,
        inset: (x: 10pt, y: 8pt),
        [
          #align(right)[
            #text(
              size: 7pt,
              weight: "bold",
              tracking: 0.7pt,
              fill: if is-settled { rgb("#13774b") } else { rgb("#2c4687") },
            )[
              #if is-settled [BALANCE DUE] else [AMOUNT DUE (#data.invoice.currency)]
            ]
            #v(3pt)
            #text(
              size: 16pt,
              weight: "bold",
              fill: if is-settled { rgb("#13774b") } else { rgb("#1e3a8a") },
            )[#data.invoice.amount_due_formatted]
            #v(2pt)
            #text(
              size: 7.5pt,
              fill: if is-settled { rgb("#13774b") } else { rgb("#475569") },
            )[
              #{
                if data.invoice.status_code == "PAID" [Paid in full]
                else if data.invoice.status_code == "VOID" [Voided]
                else [Due #data.invoice.due_date]
              }
            ]
          ]
        ],
      )
    ],
  ),
)

#v(12pt)

// Invoice Title Banner
#text(size: 9.5pt, weight: "semibold", fill: rgb("#1e293b"))[#data.invoice.title]
#v(6pt)

// Clean Hairline Itemized Table
#table(
  columns: (1fr, 44pt, 86pt, 90pt),
  align: (left, right, right, right),
  stroke: none,
  inset: (x: 8pt, y: 7pt),
  fill: (_, row) => if row == 0 { rgb("#f1f5f9") } else { none },
  table.header(
    text(size: 7.25pt, weight: "bold", tracking: 0.6pt, fill: rgb("#475569"))[DESCRIPTION],
    text(size: 7.25pt, weight: "bold", tracking: 0.6pt, fill: rgb("#475569"))[QTY],
    text(size: 7.25pt, weight: "bold", tracking: 0.6pt, fill: rgb("#475569"))[UNIT PRICE],
    text(size: 7.25pt, weight: "bold", tracking: 0.6pt, fill: rgb("#475569"))[AMOUNT],
  ),
  ..for item in data.invoice.items {
    (
      [#text(weight: "medium", fill: rgb("#0f172a"))[#item.description]],
      [#text(fill: rgb("#334155"))[#item.quantity]],
      [#text(fill: rgb("#334155"))[#item.unit_price_formatted]],
      [#text(weight: "semibold", fill: rgb("#0f172a"))[#item.line_total_formatted]],
      table.hline(stroke: 0.5pt + rgb("#e2e8f0")),
    )
  }
)

#v(8pt)

// Compact Right-Aligned Totals
#align(right)[
  #box(
    width: 225pt,
    grid(
      columns: (1fr, auto),
      row-gutter: 5.5pt,
      align: (left, right),
      text(size: 8.5pt, fill: rgb("#64748b"))[Subtotal (#data.invoice.currency)],
      text(size: 8.5pt, fill: rgb("#334155"))[#data.invoice.total_formatted],
      grid.hline(stroke: 0.5pt + rgb("#cbd5e1")),
      text(size: 9pt, weight: "semibold", fill: rgb("#0f172a"))[Total],
      text(size: 9pt, weight: "semibold", fill: rgb("#0f172a"))[#data.invoice.total_formatted],
      text(size: 10pt, weight: "bold", fill: rgb("#4161b1"))[Amount Due],
      text(size: 10pt, weight: "bold", fill: rgb("#4161b1"))[#data.invoice.amount_due_formatted],
    ),
  )
]

#v(14pt)

// Compact 2-Column Remittance & Notes Footer Card (keeps invoice tightly on 1 page)
#box(
  width: 100%,
  fill: rgb("#f8fafc"),
  stroke: 0.6pt + rgb("#cbd5e1"),
  radius: 6pt,
  inset: 10pt,
  grid(
    columns: if data.invoice.notes != "" { (1.35fr, 1fr) } else { (1fr,) },
    gutter: 14pt,
    [
      #text(size: 7.25pt, weight: "bold", tracking: 0.6pt, fill: rgb("#1e293b"))[
        CHECK / ACH REMITTANCE INSTRUCTIONS
      ]
      #v(4pt)
      #set par(leading: 0.55em)
      #text(size: 8pt, fill: rgb("#334155"))[#data.issuer.remittance_instructions]
      #v(5pt)
      #text(size: 7.75pt, weight: "medium", fill: rgb("#4161b1"))[
        Reference Invoice #strong[#data.invoice.invoice_number] on check memo or ACH addendum.
      ]
    ],
    ..if data.invoice.notes != "" {
      (
        [
          #text(size: 7.25pt, weight: "bold", tracking: 0.6pt, fill: rgb("#1e293b"))[
            NOTES & CONTRACT TERMS
          ]
          #v(4pt)
          #set par(leading: 0.55em)
          #text(size: 8pt, fill: rgb("#475569"))[#data.invoice.notes]
        ],
      )
    } else { () },
  ),
)
