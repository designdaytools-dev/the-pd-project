from datetime import date, timedelta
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


def _add_one_year(value: date) -> date:
    try:
        return value.replace(year=value.year + 1)
    except ValueError:
        # Handle Feb 29 -> Feb 28 on non-leap years.
        return value.replace(year=value.year + 1, day=28)


def is_school_automation_enabled(
    school: School,
    profile: PlatformBillingProfile | None = None,
) -> bool:
    if school.billing_automation_mode == School.BillingAutomationMode.AUTOMATED:
        return True
    if school.billing_automation_mode == School.BillingAutomationMode.MANUAL:
        return False
    active_profile = profile or PlatformBillingProfile.load()
    return bool(active_profile.billing_automation_enabled)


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
def save_school_invoice(*, invoice: SchoolInvoice, actor: Any = None) -> SchoolInvoice:
    is_new = invoice._state.adding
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

    if is_new:
        actor_user = actor if getattr(actor, "is_authenticated", False) else None
        BillingAuditLog.objects.create(
            school=invoice.school,
            actor=actor_user,
            action="invoice_created",
            old_status=invoice.school.billing_status,
            new_status=invoice.school.billing_status,
            reason=f"Invoice {invoice.invoice_number} created ({invoice.status}).",
            invoice=invoice,
        )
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

    if locked_inv.period_end and (
        locked_inv.school.subscription_ends_at is None
        or locked_inv.period_end > locked_inv.school.subscription_ends_at
    ):
        locked_inv.school.subscription_ends_at = locked_inv.period_end
        locked_inv.school.save(update_fields=["subscription_ends_at", "updated_at"])

    set_school_billing_status(
        school=locked_inv.school,
        new_status=School.BillingStatus.ACTIVE,
        actor=actor,
        reason=f"Invoice {locked_inv.invoice_number} marked PAID.",
        action="invoice_marked_paid_and_activated",
        invoice=locked_inv,
    )
    return locked_inv


@transaction.atomic
def generate_renewal_invoice_for_school(
    *,
    school: School,
    actor: Any = None,
    as_of_date: date | None = None,
    status: str = SchoolInvoice.Status.SENT,
) -> SchoolInvoice:
    profile = PlatformBillingProfile.load()
    today = as_of_date or timezone.localdate()

    if school.subscription_ends_at and school.subscription_ends_at >= today - timedelta(days=365):
        period_start = school.subscription_ends_at + timedelta(days=1)
    else:
        period_start = today
    period_end = _add_one_year(period_start) - timedelta(days=1)
    terms_days = int(profile.default_payment_terms_days or 30)
    due_date = today + timedelta(days=terms_days)

    plan_label = (school.plan_name or "Annual School License").strip()
    amount_cents = max(int(school.annual_price_cents or 0), 0)
    period_text = f"{period_start.strftime('%b %d, %Y')} – {period_end.strftime('%b %d, %Y')}"
    title = f"{period_start.year}–{period_end.year} {plan_label}"

    invoice = SchoolInvoice(
        school=school,
        title=title,
        period_start=period_start,
        period_end=period_end,
        issued_date=today,
        due_date=due_date,
        status=status,
        currency="USD",
        amount_cents=amount_cents,
        line_items=[
            {
                "description": f"{plan_label} ({period_text})",
                "quantity": 1,
                "unit_price_cents": amount_cents,
            }
        ],
        notes=f"Net {terms_days} annual renewal for {school.name}.",
    )
    return save_school_invoice(invoice=invoice, actor=actor)


def run_daily_billing_automation(*, as_of_date: date | None = None) -> dict[str, int]:
    profile = PlatformBillingProfile.load()
    today = as_of_date or timezone.localdate()
    summary = {
        "invoices_generated": 0,
        "invoices_marked_overdue": 0,
        "schools_marked_past_due": 0,
        "schools_marked_read_only": 0,
        "schools_suspended": 0,
    }

    for school in School.objects.filter(is_active=True):
        if not is_school_automation_enabled(school, profile):
            continue

        # 1. Auto-issue renewal invoice within lead window when annual_price_cents is configured.
        if (
            school.subscription_ends_at
            and school.annual_price_cents > 0
            and today
            >= school.subscription_ends_at - timedelta(days=profile.renewal_invoice_lead_days)
        ):
            next_period_start = school.subscription_ends_at + timedelta(days=1)
            already_billed = (
                SchoolInvoice.objects.filter(
                    school=school,
                    period_start=next_period_start,
                )
                .exclude(status=SchoolInvoice.Status.VOID)
                .exists()
            )
            if not already_billed:
                generate_renewal_invoice_for_school(school=school, as_of_date=today)
                summary["invoices_generated"] += 1

        # 2. Mark SENT invoices past due_date as OVERDUE.
        due_invoices = list(
            SchoolInvoice.objects.filter(
                school=school,
                status=SchoolInvoice.Status.SENT,
                due_date__lt=today,
            )
        )
        for inv in due_invoices:
            inv.status = SchoolInvoice.Status.OVERDUE
            inv.save(update_fields=["status", "updated_at"])
            BillingAuditLog.objects.create(
                school=school,
                actor=None,
                action="automation_invoice_overdue",
                old_status=school.billing_status,
                new_status=school.billing_status,
                reason=f"Invoice {inv.invoice_number} passed due date ({inv.due_date}).",
                invoice=inv,
            )
            summary["invoices_marked_overdue"] += 1

        # 3. Escalate school billing_status based on oldest open OVERDUE invoice.
        oldest_overdue = (
            SchoolInvoice.objects.filter(
                school=school,
                status=SchoolInvoice.Status.OVERDUE,
                due_date__isnull=False,
            )
            .order_by("due_date")
            .first()
        )
        if oldest_overdue is None or oldest_overdue.due_date is None:
            continue

        days_overdue = (today - oldest_overdue.due_date).days
        if (
            profile.suspend_grace_days > 0
            and days_overdue >= profile.suspend_grace_days
            and school.billing_status != School.BillingStatus.SUSPENDED
        ):
            set_school_billing_status(
                school=school,
                new_status=School.BillingStatus.SUSPENDED,
                action="automation_suspended",
                reason=(
                    f"Invoice {oldest_overdue.invoice_number} is {days_overdue} days overdue "
                    f"(suspend grace: {profile.suspend_grace_days}d)."
                ),
                invoice=oldest_overdue,
            )
            summary["schools_suspended"] += 1
        elif (
            profile.read_only_grace_days > 0
            and days_overdue >= profile.read_only_grace_days
            and school.billing_status
            in {School.BillingStatus.ACTIVE, School.BillingStatus.PAST_DUE}
        ):
            set_school_billing_status(
                school=school,
                new_status=School.BillingStatus.READ_ONLY,
                action="automation_read_only",
                reason=(
                    f"Invoice {oldest_overdue.invoice_number} is {days_overdue} days overdue "
                    f"(read-only grace: {profile.read_only_grace_days}d)."
                ),
                invoice=oldest_overdue,
            )
            summary["schools_marked_read_only"] += 1
        elif school.billing_status == School.BillingStatus.ACTIVE:
            set_school_billing_status(
                school=school,
                new_status=School.BillingStatus.PAST_DUE,
                action="automation_past_due",
                reason=f"Invoice {oldest_overdue.invoice_number} is past due.",
                invoice=oldest_overdue,
            )
            summary["schools_marked_past_due"] += 1

    return summary
