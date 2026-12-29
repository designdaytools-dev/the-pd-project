from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.schools.models import (
    BillingAuditLog,
    PlatformBillingProfile,
    School,
    SchoolInvoice,
)
from apps.schools.services import invalidate_school_domains_cache
from common.errors import RuleViolation


def normalize_invoice_line_items(raw_items: Any) -> tuple[list[dict[str, Any]], int]:
    if raw_items is None or raw_items == []:
        return [], 0
    if not isinstance(raw_items, list):
        raise RuleViolation("Invoice line_items must be a list.", code="invalid_line_items")

    normalized: list[dict[str, Any]] = []
    total_cents = 0
    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            raise RuleViolation(
                f"Line item #{idx} must be an object.",
                code="invalid_line_items",
            )
        description = str(item.get("description", "")).strip()
        if not description:
            raise RuleViolation(
                f"Line item #{idx} requires a description.",
                code="invalid_line_items",
            )
        try:
            quantity = int(item.get("quantity", 1))
            unit_price_cents = int(item.get("unit_price_cents", 0))
        except (TypeError, ValueError) as exc:
            raise RuleViolation(
                f"Line item #{idx} quantity and unit_price_cents must be integers.",
                code="invalid_line_items",
            ) from exc
        if quantity < 1:
            raise RuleViolation(
                f"Line item #{idx} quantity must be at least 1.",
                code="invalid_line_items",
            )
        if unit_price_cents < 0:
            raise RuleViolation(
                f"Line item #{idx} unit_price_cents cannot be negative.",
                code="invalid_line_items",
            )
        normalized.append(
            {
                "description": description,
                "quantity": quantity,
                "unit_price_cents": unit_price_cents,
            }
        )
        total_cents += quantity * unit_price_cents
    return normalized, total_cents


@transaction.atomic
def generate_next_invoice_number(year: int | None = None) -> str:
    # Ensure singleton row exists and lock it to serialize sequence generation across workers,
    # including the very first invoice of a calendar year.
    PlatformBillingProfile.load()
    PlatformBillingProfile.objects.select_for_update().filter(pk=1).first()

    target_year = year or timezone.localdate().year
    prefix = f"PD-{target_year}-"
    existing_numbers = list(
        SchoolInvoice.objects.select_for_update()
        .filter(invoice_number__startswith=prefix)
        .values_list("invoice_number", flat=True)
    )
    max_seq = 0
    for inv_no in existing_numbers:
        suffix = inv_no[len(prefix) :]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return f"{prefix}{max_seq + 1:04d}"


@transaction.atomic
def save_school_invoice(*, invoice: SchoolInvoice) -> SchoolInvoice:
    normalized_items, computed_cents = normalize_invoice_line_items(invoice.line_items)
    invoice.line_items = normalized_items
    if normalized_items:
        invoice.amount_cents = computed_cents
    elif invoice.amount_cents < 0:
        raise RuleViolation("Invoice amount_cents cannot be negative.", code="invalid_amount")

    if not (invoice.invoice_number or "").strip():
        year = invoice.issued_date.year if invoice.issued_date else None
        invoice.invoice_number = generate_next_invoice_number(year=year)
    else:
        invoice.invoice_number = invoice.invoice_number.strip()

    if invoice.status == SchoolInvoice.Status.PAID and invoice.paid_at is None:
        invoice.paid_at = timezone.now()

    invoice.save()
    return invoice


@transaction.atomic
def set_school_billing_status(
    *,
    school: School,
    new_status: str,
    actor: Any = None,
    reason: str = "",
    action: str = "billing_status_updated",
    invoice: SchoolInvoice | None = None,
) -> School:
    if new_status not in School.BillingStatus.values:
        raise RuleViolation(f"Invalid billing status: {new_status}", code="invalid_billing_status")

    locked_school = School.objects.select_for_update().get(pk=school.pk)
    old_status = locked_school.billing_status
    locked_school.billing_status = new_status
    locked_school.save(update_fields=["billing_status", "updated_at"])

    actor_user = actor if getattr(actor, "is_authenticated", False) else None
    BillingAuditLog.objects.create(
        school=locked_school,
        actor=actor_user,
        action=action,
        old_status=old_status,
        new_status=new_status,
        reason=reason.strip(),
        invoice=invoice,
    )

    invalidate_school_domains_cache(locked_school)
    transaction.on_commit(lambda: invalidate_school_domains_cache(locked_school))

    school.billing_status = new_status
    return locked_school


@transaction.atomic
def mark_invoice_paid_and_activate(
    *,
    invoice: SchoolInvoice,
    actor: Any = None,
    payment_method: str = "",
    payment_reference: str = "",
) -> SchoolInvoice:
    locked_inv = (
        SchoolInvoice.objects.select_for_update(of=("self",))
        .select_related("school")
        .get(pk=invoice.pk)
    )
    if not locked_inv.invoice_number:
        year = locked_inv.issued_date.year if locked_inv.issued_date else None
        locked_inv.invoice_number = generate_next_invoice_number(year=year)

    locked_inv.status = SchoolInvoice.Status.PAID
    if locked_inv.paid_at is None:
        locked_inv.paid_at = timezone.now()
    if payment_method:
        locked_inv.payment_method = payment_method
    if payment_reference:
        locked_inv.payment_reference = payment_reference.strip()
    locked_inv.save()

    set_school_billing_status(
        school=locked_inv.school,
        new_status=School.BillingStatus.ACTIVE,
        actor=actor,
        reason=f"Invoice {locked_inv.invoice_number} marked PAID.",
        action="invoice_marked_paid_and_activated",
        invoice=locked_inv,
    )
    return locked_inv
