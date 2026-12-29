import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

import typst

from apps.schools.models import PlatformBillingProfile, School, SchoolInvoice

TEMPLATE_PATH = Path(__file__).resolve().parent / "templates" / "schools" / "invoice.typ"
FONTS_DIR = TEMPLATE_PATH.parent / "fonts"


def format_cents(amount_cents: int, currency: str = "USD") -> str:
    dollars = amount_cents / 100.0
    if currency.upper() == "USD":
        return f"${dollars:,.2f}"
    return f"{currency.upper()} {dollars:,.2f}"


def _build_invoice_payload(
    *,
    invoice: SchoolInvoice,
    school: School,
    profile: PlatformBillingProfile,
    logo_filename: str,
) -> dict[str, Any]:
    currency = (invoice.currency or "USD").upper()
    items_payload: list[dict[str, Any]] = []

    raw_items = invoice.line_items if isinstance(invoice.line_items, list) else []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        qty = int(item.get("quantity", 1))
        unit_cents = int(item.get("unit_price_cents", 0))
        items_payload.append(
            {
                "description": str(item.get("description", "")).strip() or invoice.title,
                "quantity": str(qty),
                "unit_price_formatted": format_cents(unit_cents, currency),
                "line_total_formatted": format_cents(qty * unit_cents, currency),
            }
        )

    if not items_payload:
        items_payload.append(
            {
                "description": invoice.title,
                "quantity": "1",
                "unit_price_formatted": format_cents(invoice.amount_cents, currency),
                "line_total_formatted": format_cents(invoice.amount_cents, currency),
            }
        )

    period_display = ""
    if invoice.period_start and invoice.period_end:
        period_display = (
            f"{invoice.period_start.strftime('%b %d, %Y')} – "
            f"{invoice.period_end.strftime('%b %d, %Y')}"
        )
    elif invoice.period_start:
        period_display = f"From {invoice.period_start.strftime('%b %d, %Y')}"
    elif invoice.period_end:
        period_display = f"Through {invoice.period_end.strftime('%b %d, %Y')}"

    paid_display = ""
    if invoice.status == SchoolInvoice.Status.PAID and invoice.paid_at:
        paid_str = invoice.paid_at.strftime("%b %d, %Y")
        if invoice.payment_method:
            paid_str = f"{paid_str} ({invoice.get_payment_method_display()})"
        paid_display = paid_str

    is_settled = invoice.status in {SchoolInvoice.Status.PAID, SchoolInvoice.Status.VOID}
    amount_due_cents = 0 if is_settled else invoice.amount_cents

    contact_parts = [p for p in [profile.billing_email, profile.support_email] if p]
    dedup_contacts: list[str] = []
    for email in contact_parts:
        if email not in dedup_contacts:
            dedup_contacts.append(email)

    remittance = profile.payment_instructions.strip()
    if not remittance:
        payable_line = f"Make checks payable to {profile.company_name}."
        if profile.mailing_address.strip():
            payable_line += f" Mail to: {profile.mailing_address.strip()}."
        if profile.billing_email:
            payable_line += f" For ACH/wire details, contact {profile.billing_email}."
        remittance = payable_line

    footer_note = (
        profile.invoice_footer_note.strip()
        or f"Thank you for partnering with {profile.company_name}."
    )

    company_name = (profile.company_name or "PD Project Inc.").strip()
    address_lines = [line.strip() for line in profile.mailing_address.splitlines() if line.strip()]
    if address_lines and address_lines[0].lower() == company_name.lower():
        address_lines = address_lines[1:]
    address_inline = " · ".join(address_lines)

    return {
        "issuer": {
            "company_name": company_name,
            "logo_filename": logo_filename,
            "mailing_address": profile.mailing_address.strip(),
            "address_inline": address_inline,
            "contact_line": " · ".join(dedup_contacts),
            "remittance_instructions": remittance,
            "footer_note": footer_note,
        },
        "school": {
            "name": school.name,
            "plan_name": school.plan_name or "Annual School License",
            "billing_contact_email": school.billing_contact_email or "",
        },
        "invoice": {
            "invoice_number": invoice.invoice_number or "DRAFT",
            "po_number": invoice.po_number.strip() or "—",
            "title": invoice.title,
            "status_code": invoice.status,
            "status_label": invoice.status.upper(),
            "issued_date": (
                invoice.issued_date.strftime("%b %d, %Y") if invoice.issued_date else "—"
            ),
            "due_date": invoice.due_date.strftime("%b %d, %Y")
            if invoice.due_date
            else "Upon Receipt",
            "period_display": period_display,
            "paid_display": paid_display,
            "currency": currency,
            "items": items_payload,
            "total_formatted": format_cents(invoice.amount_cents, currency),
            "amount_due_formatted": format_cents(amount_due_cents, currency),
            "notes": invoice.notes.strip(),
        },
    }


def render_invoice_pdf(
    *,
    invoice: SchoolInvoice,
    profile: PlatformBillingProfile | None = None,
) -> bytes:
    billing_profile = profile or PlatformBillingProfile.load()
    school = invoice.school

    has_logo = False
    logo_ext = ".png"
    if billing_profile.logo and billing_profile.logo.name:
        suffix = Path(billing_profile.logo.name).suffix.lower()
        if suffix in {".png", ".jpg", ".jpeg", ".svg", ".webp"}:
            logo_ext = suffix
            try:
                has_logo = billing_profile.logo.storage.exists(billing_profile.logo.name)
            except Exception:
                has_logo = False

    font_paths = [str(FONTS_DIR)] if FONTS_DIR.exists() else []

    if not has_logo:
        payload = _build_invoice_payload(
            invoice=invoice,
            school=school,
            profile=billing_profile,
            logo_filename="",
        )
        pdf_bytes = typst.compile(
            str(TEMPLATE_PATH),
            root=str(TEMPLATE_PATH.parent),
            font_paths=font_paths,
            sys_inputs={"payload": json.dumps(payload)},
        )
        return bytes(pdf_bytes)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        typ_copy = tmp_path / "invoice.typ"
        logo_name = f"logo{logo_ext}"
        logo_copy = tmp_path / logo_name
        shutil.copyfile(TEMPLATE_PATH, typ_copy)
        with billing_profile.logo.open("rb") as src, logo_copy.open("wb") as dst:
            shutil.copyfileobj(src, dst)

        payload = _build_invoice_payload(
            invoice=invoice,
            school=school,
            profile=billing_profile,
            logo_filename=logo_name,
        )
        pdf_bytes = typst.compile(
            str(typ_copy),
            root=str(tmp_path),
            font_paths=font_paths,
            sys_inputs={"payload": json.dumps(payload)},
        )
        return bytes(pdf_bytes)
