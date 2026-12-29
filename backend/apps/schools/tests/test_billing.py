import json
from datetime import date

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from apps.accounts import services as auth_services
from apps.rbac.models import Role
from apps.rbac.services import seed_default_roles, upsert_school_member
from apps.schools.billing_services import (
    generate_renewal_invoice_for_school,
    mark_invoice_paid_and_activate,
    run_daily_billing_automation,
    save_school_invoice,
    set_school_billing_status,
)
from apps.schools.invoice_pdf import FONTS_DIR, TEMPLATE_PATH, _build_invoice_payload
from apps.schools.models import (
    BillingAuditLog,
    PlatformBillingProfile,
    School,
    SchoolDomain,
    SchoolInvoice,
)
from apps.schools.services import domain_cache_key, school_cache_key


def _setup_school_with_users(slug: str, domain: str):
    school = School.objects.create(
        name=f"School {slug}",
        slug=slug,
        allow_access_code_login=True,
        plan_name="Annual School License",
        subscription_ends_at=date(2027, 6, 30),
        billing_contact_email=f"billing@{slug}.edu",
    )
    SchoolDomain.objects.create(school=school, domain=domain, is_primary=True, is_verified=True)
    seed_default_roles(school)
    admin_role = Role.objects.get(school=school, slug="school-admin")
    teacher_role = Role.objects.get(school=school, slug="teacher")
    admin_member = upsert_school_member(
        school=school,
        email=f"admin@{slug}.edu",
        full_name="School Admin",
        role=admin_role,
    )
    teacher_member = upsert_school_member(
        school=school,
        email=f"teacher@{slug}.edu",
        full_name="Faculty Teacher",
        role=teacher_role,
    )
    return school, admin_member, teacher_member


def _login_client(member, domain: str) -> tuple[Client, str]:
    generated = auth_services.generate_access_code(member=member)
    client = Client()
    client.get("/api/v1/schools/current", HTTP_HOST=domain)
    csrf = client.cookies["csrftoken"].value
    res = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code}),
        content_type="application/json",
        HTTP_HOST=domain,
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert res.status_code == 200
    return client, client.cookies["csrftoken"].value


@pytest.mark.django_db
def test_invoice_auto_numbering_totals_and_mark_paid_activates_school() -> None:
    cache.clear()
    user_model = get_user_model()
    superadmin = user_model.objects.create_superuser(
        username="billing_ops",
        email="ops@pdproject.org",
        password=None,
    )
    school, _, _ = _setup_school_with_users("num", "num.localhost")
    set_school_billing_status(
        school=school,
        new_status=School.BillingStatus.SUSPENDED,
        actor=superadmin,
        reason="Overdue annual renewal",
    )

    inv1 = save_school_invoice(
        invoice=SchoolInvoice(
            school=school,
            title="2026-2027 Annual License",
            issued_date=date(2026, 9, 1),
            due_date=date(2026, 10, 1),
            status=SchoolInvoice.Status.SENT,
            line_items=[
                {
                    "description": "Annual School Platform License",
                    "quantity": 1,
                    "unit_price_cents": 420000,
                },
                {
                    "description": "Custom Survey Onboarding",
                    "quantity": 2,
                    "unit_price_cents": 50000,
                },
            ],
        )
    )
    inv2 = save_school_invoice(
        invoice=SchoolInvoice(
            school=school,
            title="Mid-Year Add-on",
            issued_date=date(2026, 11, 1),
            status=SchoolInvoice.Status.DRAFT,
            amount_cents=75000,
        )
    )

    assert inv1.invoice_number == "PD-2026-0001"
    assert inv1.amount_cents == 520000
    assert inv2.invoice_number == "PD-2026-0002"
    assert inv2.amount_cents == 75000

    paid_inv = mark_invoice_paid_and_activate(
        invoice=inv1,
        actor=superadmin,
        payment_method=SchoolInvoice.PaymentMethod.ACH,
        payment_reference="ACH-98412",
    )
    school.refresh_from_db()
    assert paid_inv.status == SchoolInvoice.Status.PAID
    assert paid_inv.paid_at is not None
    assert paid_inv.payment_reference == "ACH-98412"
    assert school.billing_status == School.BillingStatus.ACTIVE

    latest_log = BillingAuditLog.objects.filter(school=school).first()
    assert latest_log is not None
    assert latest_log.old_status == School.BillingStatus.SUSPENDED
    assert latest_log.new_status == School.BillingStatus.ACTIVE
    assert latest_log.invoice_id == inv1.id
    assert latest_log.actor_id == superadmin.id


@pytest.mark.django_db
def test_valkey_tenant_cache_invalidated_immediately_on_status_change() -> None:
    cache.clear()
    school, admin_member, _ = _setup_school_with_users("cache", "cache.localhost")
    client, _ = _login_client(admin_member, "cache.localhost")

    # Warm the 60s tenant cache and confirm normal access succeeds
    ok_res = client.get("/api/v1/roster/members", HTTP_HOST="cache.localhost")
    assert ok_res.status_code == 200
    assert cache.get(domain_cache_key("cache.localhost")) == str(school.id)
    cached_school = cache.get(school_cache_key(str(school.id)))
    assert isinstance(cached_school, School)
    assert cached_school.billing_status == School.BillingStatus.ACTIVE

    # Flip status via service -> must bust 60s cache immediately and log audit
    set_school_billing_status(
        school=school,
        new_status=School.BillingStatus.SUSPENDED,
        reason="Non-payment lock",
    )
    assert cache.get(domain_cache_key("cache.localhost")) is None
    assert cache.get(school_cache_key(str(school.id))) is None
    assert BillingAuditLog.objects.filter(
        school=school,
        old_status=School.BillingStatus.ACTIVE,
        new_status=School.BillingStatus.SUSPENDED,
    ).exists()

    # Immediate next request is blocked without waiting for 60s TTL expiry
    blocked_res = client.get("/api/v1/roster/members", HTTP_HOST="cache.localhost")
    assert blocked_res.status_code == 403
    assert blocked_res.json()["code"] == "school_suspended"


@pytest.mark.django_db
def test_billing_lock_modes_suspended_read_only_and_past_due() -> None:
    cache.clear()
    school, admin_member, _ = _setup_school_with_users("locks", "locks.localhost")
    invoice = save_school_invoice(
        invoice=SchoolInvoice(
            school=school,
            title="Annual Renewal",
            issued_date=date(2026, 8, 1),
            due_date=date(2026, 9, 1),
            status=SchoolInvoice.Status.OVERDUE,
            amount_cents=350000,
        )
    )
    client, csrf = _login_client(admin_member, "locks.localhost")

    # 1. PAST_DUE -> full access continues (reads + writes allowed)
    set_school_billing_status(school=school, new_status=School.BillingStatus.PAST_DUE)
    past_due_write = client.post(
        "/api/v1/schools/admin/divisions",
        data=json.dumps({"name": "Upper School"}),
        content_type="application/json",
        HTTP_HOST="locks.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert past_due_write.status_code == 200

    # 2. READ_ONLY -> GET reads allowed, /api/v1/auth/* allowed, mutations blocked with 403
    set_school_billing_status(school=school, new_status=School.BillingStatus.READ_ONLY)
    ro_read = client.get("/api/v1/roster/members", HTTP_HOST="locks.localhost")
    assert ro_read.status_code == 200

    ro_write = client.post(
        "/api/v1/schools/admin/divisions",
        data=json.dumps({"name": "Middle School"}),
        content_type="application/json",
        HTTP_HOST="locks.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert ro_write.status_code == 403
    assert ro_write.json()["code"] == "school_read_only"

    # Auth login still works in READ_ONLY mode
    fresh_client, fresh_csrf = _login_client(admin_member, "locks.localhost")

    # 3. SUSPENDED -> blocks /api/v1/* except /schools/current, /auth/logout, /admin/billing*
    set_school_billing_status(school=school, new_status=School.BillingStatus.SUSPENDED)

    current_res = fresh_client.get("/api/v1/schools/current", HTTP_HOST="locks.localhost")
    assert current_res.status_code == 200
    assert current_res.json()["billing_status"] == "SUSPENDED"
    assert "plan_name" not in current_res.json()

    roster_res = fresh_client.get("/api/v1/roster/members", HTTP_HOST="locks.localhost")
    assert roster_res.status_code == 403
    assert roster_res.json()["code"] == "school_suspended"

    settings_res = fresh_client.get("/api/v1/schools/admin/settings", HTTP_HOST="locks.localhost")
    assert settings_res.status_code == 403
    assert settings_res.json()["code"] == "school_suspended"

    billing_res = fresh_client.get("/api/v1/schools/admin/billing", HTTP_HOST="locks.localhost")
    assert billing_res.status_code == 200
    assert billing_res.json()["billing_status"] == "SUSPENDED"
    assert billing_res.json()["balance_due_cents"] == 350000

    pdf_res = fresh_client.get(
        f"/api/v1/schools/admin/billing/invoices/{invoice.id}/pdf",
        HTTP_HOST="locks.localhost",
    )
    assert pdf_res.status_code == 200
    assert pdf_res["Content-Type"] == "application/pdf"
    pdf_bytes = b"".join(pdf_res.streaming_content)
    assert pdf_bytes.startswith(b"%PDF-")

    logout_res = fresh_client.post(
        "/api/v1/auth/logout",
        HTTP_HOST="locks.localhost",
        HTTP_X_CSRFTOKEN=fresh_csrf,
    )
    assert logout_res.status_code == 200


@pytest.mark.django_db
def test_admin_billing_rbac_draft_filtering_and_cross_tenant_404() -> None:
    cache.clear()
    profile = PlatformBillingProfile.load()
    profile.company_name = "PD Project Inc."
    profile.billing_email = "billing@pdproject.org"
    profile.support_email = "support@pdproject.org"
    profile.payment_instructions = "Send ACH to Routing 000000000 or mail check."
    profile.save()

    school_a, admin_a, teacher_a = _setup_school_with_users("tenanta", "tenanta.localhost")
    school_b, _, _ = _setup_school_with_users("tenantb", "tenantb.localhost")

    draft_inv_a = save_school_invoice(
        invoice=SchoolInvoice(
            school=school_a,
            title="Draft Internal Quote",
            status=SchoolInvoice.Status.DRAFT,
            amount_cents=99900,
        )
    )
    sent_inv_a = save_school_invoice(
        invoice=SchoolInvoice(
            school=school_a,
            po_number="PO-2026-44",
            title="2026-2027 License",
            status=SchoolInvoice.Status.SENT,
            line_items=[
                {
                    "description": "Annual School License",
                    "quantity": 1,
                    "unit_price_cents": 400000,
                }
            ],
        )
    )
    paid_inv_a = save_school_invoice(
        invoice=SchoolInvoice(
            school=school_a,
            title="Prior Year License",
            status=SchoolInvoice.Status.PAID,
            amount_cents=380000,
        )
    )
    sent_inv_b = save_school_invoice(
        invoice=SchoolInvoice(
            school=school_b,
            title="School B License",
            status=SchoolInvoice.Status.SENT,
            amount_cents=500000,
        )
    )

    # Teacher without admin_setup is denied
    teacher_client, _ = _login_client(teacher_a, "tenanta.localhost")
    teacher_billing = teacher_client.get(
        "/api/v1/schools/admin/billing",
        HTTP_HOST="tenanta.localhost",
    )
    assert teacher_billing.status_code == 403

    teacher_pdf = teacher_client.get(
        f"/api/v1/schools/admin/billing/invoices/{sent_inv_a.id}/pdf",
        HTTP_HOST="tenanta.localhost",
    )
    assert teacher_pdf.status_code == 403

    # School A admin sees only non-draft invoices for School A
    admin_client_a, _ = _login_client(admin_a, "tenanta.localhost")
    overview_res = admin_client_a.get(
        "/api/v1/schools/admin/billing",
        HTTP_HOST="tenanta.localhost",
    )
    assert overview_res.status_code == 200
    body = overview_res.json()
    assert body["remittance"]["billing_email"] == "billing@pdproject.org"
    assert body["remittance"]["payment_instructions"].startswith("Send ACH")
    assert body["balance_due_cents"] == 400000
    returned_ids = {inv["id"] for inv in body["invoices"]}
    assert returned_ids == {str(sent_inv_a.id), str(paid_inv_a.id)}
    assert str(draft_inv_a.id) not in returned_ids
    assert str(sent_inv_b.id) not in returned_ids

    # Cross-tenant PDF fetch returns strict 404
    cross_pdf = admin_client_a.get(
        f"/api/v1/schools/admin/billing/invoices/{sent_inv_b.id}/pdf",
        HTTP_HOST="tenanta.localhost",
    )
    assert cross_pdf.status_code == 404

    # Draft invoice PDF fetch via school portal also returns 404
    draft_pdf = admin_client_a.get(
        f"/api/v1/schools/admin/billing/invoices/{draft_inv_a.id}/pdf",
        HTTP_HOST="tenanta.localhost",
    )
    assert draft_pdf.status_code == 404

    # Own sent invoice PDF streams valid %PDF vector output
    own_pdf = admin_client_a.get(
        f"/api/v1/schools/admin/billing/invoices/{sent_inv_a.id}/pdf",
        HTTP_HOST="tenanta.localhost",
    )
    assert own_pdf.status_code == 200
    assert own_pdf["Content-Type"] == "application/pdf"
    own_pdf_bytes = b"".join(own_pdf.streaming_content)
    assert own_pdf_bytes.startswith(b"%PDF-")
    assert len(own_pdf_bytes) > 1000


@pytest.mark.django_db
def test_unfold_admin_billing_singleton_and_invoice_pdf_download(client: Client) -> None:
    user_model = get_user_model()
    superadmin = user_model.objects.create_superuser(
        username="unfold_super",
        email="super@pdproject.org",
        password=None,
    )
    client.force_login(superadmin)

    # Singleton PlatformBillingProfile changelist redirects straight to pk=1 change view
    singleton_res = client.get("/admin/schools/platformbillingprofile/")
    assert singleton_res.status_code == 302
    assert singleton_res["Location"].endswith("/admin/schools/platformbillingprofile/1/change/")

    change_res = client.get(singleton_res["Location"])
    assert change_res.status_code == 200
    assert b"payment_instructions" in change_res.content

    school, _, _ = _setup_school_with_users("admtest", "admtest.localhost")
    inv = save_school_invoice(
        invoice=SchoolInvoice(
            school=school,
            title="Admin PDF Test Invoice",
            status=SchoolInvoice.Status.DRAFT,
            amount_cents=150000,
        )
    )

    # Superadmin can preview even DRAFT invoice PDFs in Unfold Admin
    admin_pdf_url = reverse("admin:schools_schoolinvoice_download_pdf", args=[inv.id])
    pdf_res = client.get(admin_pdf_url)
    assert pdf_res.status_code == 200
    assert pdf_res["Content-Type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    # Add Invoice form uses human-friendly dollar fields instead of raw JSON
    add_res = client.get("/admin/schools/schoolinvoice/add/")
    assert add_res.status_code == 200
    assert b"amount_dollars" in add_res.content
    assert b"item_1_description" in add_res.content


@pytest.mark.django_db
def test_billing_automation_manual_vs_automated_toggle_and_escalation() -> None:
    import typst

    cache.clear()
    profile = PlatformBillingProfile.load()
    profile.billing_automation_enabled = False
    profile.renewal_invoice_lead_days = 30
    profile.read_only_grace_days = 15
    profile.suspend_grace_days = 30
    profile.save()

    auto_school, _, _ = _setup_school_with_users("auto1", "auto1.localhost")
    auto_school.annual_price_cents = 450000
    auto_school.subscription_ends_at = date(2026, 7, 31)
    auto_school.save(update_fields=["annual_price_cents", "subscription_ends_at"])

    manual_school, _, _ = _setup_school_with_users("man1", "man1.localhost")
    manual_school.annual_price_cents = 450000
    manual_school.subscription_ends_at = date(2026, 7, 31)
    manual_school.billing_automation_mode = School.BillingAutomationMode.MANUAL
    manual_school.save(
        update_fields=["annual_price_cents", "subscription_ends_at", "billing_automation_mode"]
    )

    # 1. Platform toggle OFF (Manual) -> zero automated actions
    off_summary = run_daily_billing_automation(as_of_date=date(2026, 7, 15))
    assert off_summary["invoices_generated"] == 0
    assert SchoolInvoice.objects.filter(school=auto_school).count() == 0

    # 2. Platform toggle ON (Automated) -> auto_school gets renewal invoice; manual_school skipped
    profile.billing_automation_enabled = True
    profile.save(update_fields=["billing_automation_enabled"])

    on_summary = run_daily_billing_automation(as_of_date=date(2026, 7, 15))
    assert on_summary["invoices_generated"] == 1
    assert SchoolInvoice.objects.filter(school=auto_school).count() == 1
    assert SchoolInvoice.objects.filter(school=manual_school).count() == 0

    # Idempotent: running again on the same day does not duplicate the renewal invoice
    repeat_summary = run_daily_billing_automation(as_of_date=date(2026, 7, 15))
    assert repeat_summary["invoices_generated"] == 0

    # 3. Past due date -> invoice flips to OVERDUE, school flips to PAST_DUE
    inv = SchoolInvoice.objects.get(school=auto_school)
    assert inv.due_date == date(2026, 8, 14)
    overdue_summary = run_daily_billing_automation(as_of_date=date(2026, 8, 15))
    assert overdue_summary["invoices_marked_overdue"] == 1
    assert overdue_summary["schools_marked_past_due"] == 1
    auto_school.refresh_from_db()
    assert auto_school.billing_status == School.BillingStatus.PAST_DUE

    # 4. 15 days overdue -> escalates to READ_ONLY; 30 days -> SUSPENDED
    ro_summary = run_daily_billing_automation(as_of_date=date(2026, 8, 29))
    assert ro_summary["schools_marked_read_only"] == 1
    auto_school.refresh_from_db()
    assert auto_school.billing_status == School.BillingStatus.READ_ONLY

    # 5. Marking paid activates school AND extends subscription_ends_at to invoice.period_end
    mark_invoice_paid_and_activate(invoice=inv)
    auto_school.refresh_from_db()
    assert auto_school.billing_status == School.BillingStatus.ACTIVE
    assert auto_school.subscription_ends_at == inv.period_end

    # 6. Verify redesigned Typst invoice renders cleanly on a single page
    sample_inv = generate_renewal_invoice_for_school(
        school=manual_school,
        as_of_date=date(2026, 7, 15),
    )
    assert BillingAuditLog.objects.filter(
        school=manual_school,
        action="invoice_created",
        invoice=sample_inv,
    ).exists()
    payload = _build_invoice_payload(
        invoice=sample_inv,
        school=manual_school,
        profile=profile,
        logo_filename="",
    )
    rendered = typst.compile(
        str(TEMPLATE_PATH),
        root=str(TEMPLATE_PATH.parent),
        font_paths=[str(FONTS_DIR)],
        format="png",
        ppi=96,
        sys_inputs={"payload": json.dumps(payload)},
    )
    pages = rendered if isinstance(rendered, list) else [rendered]
    assert len(pages) == 1
