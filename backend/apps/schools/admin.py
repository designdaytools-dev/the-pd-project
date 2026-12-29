from uuid import UUID
from zoneinfo import available_timezones

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import AutocompleteSelectFilter
from unfold.widgets import (
    UnfoldAdminSelect2Widget,
    UnfoldAdminTextInputWidget,
    UnfoldBooleanSwitchWidget,
)

from apps.rbac.services import seed_default_roles
from apps.schools.billing_services import (
    mark_invoice_paid_and_activate,
    normalize_invoice_line_items,
    save_school_invoice,
    set_school_billing_status,
)
from apps.schools.invoice_pdf import format_cents, render_invoice_pdf
from apps.schools.models import (
    DEFAULT_FEATURE_FLAGS,
    AcademicTerm,
    BillingAuditLog,
    Department,
    Division,
    PlatformBillingProfile,
    School,
    SchoolDomain,
    SchoolInvoice,
)
from apps.schools.services import invalidate_domain_cache, invalidate_school_domains_cache
from common.errors import RuleViolation

FEATURE_FLAG_LABELS: dict[str, str] = {
    "insights": "Insights (Survey analytics, pivots, trends)",
    "takeaways": "Takeaways (Reflections & supervisor tagging)",
    "support_feedback": "Support & Feedback (Help guide, bugs, requests)",
    "goals": "Goal Planner (Phase 2)",
    "pd_log": "PD Activity Log & Budgets (Phase 2)",
    "observations": "Classroom Observations (Phase 2)",
    "peer_feedback": "Peer & 360 Feedback (Phase 2)",
    "ai_enabled": "AI Tier (LLM synthesis & AI Agent)",
    "growth_quadrant": "Growth Correlation Quadrant (School-specific)",
    "deidentified_mode": "De-identified Mode (Mask teacher names)",
    "manage_roster": "Staff Roster Management (Directory & CSV Import)",
    "manage_access_codes": "Backup Access Code Generation",
    "manage_roles": "Role & Permission Management",
    "import_surveys": "Survey Dataset Import & Index Builder",
    "admin_setup": "School Setup & Branding",
}

TIMEZONE_CHOICES: list[tuple[str, str]] = [
    (tz, tz) for tz in sorted(available_timezones()) if "/" in tz or tz == "UTC"
]


class SchoolAdminForm(forms.ModelForm):
    timezone = forms.ChoiceField(
        choices=TIMEZONE_CHOICES,
        initial="America/Los_Angeles",
        help_text="School's local timezone for term dates, schedules, and reports.",
        widget=UnfoldAdminSelect2Widget(),
    )
    allowed_email_domains_text = forms.CharField(
        required=False,
        label="Allowed email domains",
        help_text=(
            "One or more comma-separated email domains allowed for Google SSO "
            "(e.g. school.edu, staff.school.edu). Blocks personal @gmail.com logins."
        ),
        widget=UnfoldAdminTextInputWidget(attrs={"placeholder": "school.edu, staff.school.edu"}),
    )
    flag_insights = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["insights"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_takeaways = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["takeaways"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_support_feedback = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["support_feedback"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_goals = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["goals"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_pd_log = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["pd_log"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_observations = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["observations"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_peer_feedback = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["peer_feedback"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_ai_enabled = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["ai_enabled"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_growth_quadrant = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["growth_quadrant"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_deidentified_mode = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["deidentified_mode"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_manage_roster = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["manage_roster"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_manage_access_codes = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["manage_access_codes"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_manage_roles = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["manage_roles"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_import_surveys = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["import_surveys"],
        initial=False,
        widget=UnfoldBooleanSwitchWidget(),
    )
    flag_admin_setup = forms.BooleanField(
        required=False,
        label=FEATURE_FLAG_LABELS["admin_setup"],
        initial=True,
        widget=UnfoldBooleanSwitchWidget(),
    )

    class Meta:
        model = School
        exclude = ("feature_flags", "allowed_email_domains")
        help_texts = {
            "slug": "Short URL-safe ID (auto-filled from school name, e.g. oakridge-academy).",
            "logo": "Upload the school's PNG/JPG logo shown on its login screen and header.",
            "engine_version": "Keep live schools on v1; use v2 to safely test next-gen features.",
            "sso_provider": "Primary login method for teachers and supervisors.",
            "allow_access_code_login": (
                "Backup login with a pre-generated access code in case school IT blocks SSO."
            ),
            "extra_config": "Developer-only JSON for future custom settings. Leave as {}.",
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        existing_domains = (
            self.instance.allowed_email_domains
            if self.instance and isinstance(self.instance.allowed_email_domains, list)
            else []
        )
        self.fields["allowed_email_domains_text"].initial = ", ".join(existing_domains)

        current_flags = (
            self.instance.feature_flags
            if self.instance and isinstance(self.instance.feature_flags, dict)
            else {}
        )
        for key, default_value in DEFAULT_FEATURE_FLAGS.items():
            self.fields[f"flag_{key}"].initial = current_flags.get(key, default_value)

    def save(self, commit: bool = True) -> School:
        school: School = super().save(commit=False)
        raw_domains = self.cleaned_data.get("allowed_email_domains_text", "")
        parsed_domains = []
        for item in raw_domains.split(","):
            cleaned = item.strip().lower().lstrip("@")
            if cleaned and cleaned not in parsed_domains:
                parsed_domains.append(cleaned)
        school.allowed_email_domains = parsed_domains

        merged_flags = dict(school.feature_flags) if isinstance(school.feature_flags, dict) else {}
        for key in DEFAULT_FEATURE_FLAGS:
            merged_flags[key] = bool(self.cleaned_data.get(f"flag_{key}", False))
        school.feature_flags = merged_flags
        if commit:
            school.save()
            self.save_m2m()
        return school


class SchoolDomainInline(TabularInline):
    model = SchoolDomain
    extra = 1
    fields = ("domain", "is_primary", "is_verified")
    verbose_name = "Portal Domain"
    verbose_name_plural = "Portal Domains (e.g. demo.localhost locally, or pd.school.edu live)"


@admin.register(School)
class SchoolAdmin(ModelAdmin):
    form = SchoolAdminForm
    list_display = (
        "name",
        "slug",
        "billing_status_badge",
        "subscription_ends_at",
        "engine_version",
        "onboarding_status",
        "sso_provider",
        "is_active",
        "roster_actions",
    )
    list_filter = (
        "billing_status",
        "is_active",
        "engine_version",
        "onboarding_status",
        "sso_provider",
    )
    search_fields = ("name", "slug", "domains__domain", "billing_contact_email")
    prepopulated_fields = {"slug": ("name",)}
    inlines = (SchoolDomainInline,)
    actions = (
        "mark_billing_active",
        "mark_billing_past_due",
        "set_billing_read_only",
        "suspend_school_billing",
        "seed_default_rbac_roles",
    )

    fieldsets = (
        (
            "School Identity",
            {"fields": ("name", "slug", "logo", "timezone", "is_active", "onboarding_status")},
        ),
        (
            "Contract & Billing",
            {
                "fields": (
                    "billing_status",
                    "plan_name",
                    "subscription_ends_at",
                    "billing_contact_email",
                    "billing_note",
                )
            },
        ),
        (
            "Engine & Login",
            {
                "fields": (
                    "engine_version",
                    "sso_provider",
                    "allowed_email_domains_text",
                    "allow_access_code_login",
                )
            },
        ),
        (
            "Module & Feature Toggles",
            {"fields": tuple(f"flag_{key}" for key in DEFAULT_FEATURE_FLAGS)},
        ),
        (
            "Developer Extra Settings (Optional)",
            {"classes": ("collapse",), "fields": ("extra_config",)},
        ),
    )

    def save_model(self, request, obj: School, form, change: bool) -> None:
        previous_status = None
        if change and obj.pk:
            previous_status = (
                School.objects.filter(pk=obj.pk).values_list("billing_status", flat=True).first()
            )
        super().save_model(request, obj, form, change)
        if not change:
            seed_default_roles(obj)
        if previous_status is not None and previous_status != obj.billing_status:
            BillingAuditLog.objects.create(
                school=obj,
                actor=request.user if request.user.is_authenticated else None,
                action="admin_form_status_updated",
                old_status=previous_status,
                new_status=obj.billing_status,
                reason="Updated via School Admin form.",
            )
        invalidate_school_domains_cache(obj)

    @admin.display(description="Billing Status", ordering="billing_status")
    def billing_status_badge(self, obj: School) -> str:
        palette = {
            School.BillingStatus.ACTIVE: (
                "bg-emerald-100 text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300"
            ),
            School.BillingStatus.PAST_DUE: (
                "bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300"
            ),
            School.BillingStatus.READ_ONLY: (
                "bg-sky-100 text-sky-800 dark:bg-sky-500/20 dark:text-sky-300"
            ),
            School.BillingStatus.SUSPENDED: (
                "bg-rose-100 text-rose-800 dark:bg-rose-500/20 dark:text-rose-300"
            ),
        }
        classes = palette.get(obj.billing_status, "bg-base-100 text-base-700")
        return format_html(
            '<span class="inline-flex items-center rounded-full px-2.5 py-0.5 '
            'text-xs font-semibold {}">{}</span>',
            classes,
            obj.get_billing_status_display(),
        )

    def _apply_bulk_billing_status(
        self,
        request: HttpRequest,
        queryset,
        new_status: str,
        label: str,
    ) -> None:
        count = 0
        for school in queryset:
            set_school_billing_status(
                school=school,
                new_status=new_status,
                actor=request.user,
                reason=f"Admin action: {label}",
                action=f"admin_action_{new_status.lower()}",
            )
            count += 1
        self.message_user(request, f"Updated billing status to {label} for {count} school(s).")

    @admin.action(description="Mark Active")
    def mark_billing_active(self, request: HttpRequest, queryset) -> None:
        self._apply_bulk_billing_status(request, queryset, School.BillingStatus.ACTIVE, "Active")

    @admin.action(description="Mark Past Due")
    def mark_billing_past_due(self, request: HttpRequest, queryset) -> None:
        self._apply_bulk_billing_status(
            request, queryset, School.BillingStatus.PAST_DUE, "Past Due"
        )

    @admin.action(description="Set Read-Only")
    def set_billing_read_only(self, request: HttpRequest, queryset) -> None:
        self._apply_bulk_billing_status(
            request, queryset, School.BillingStatus.READ_ONLY, "Read-Only"
        )

    @admin.action(description="Suspend School")
    def suspend_school_billing(self, request: HttpRequest, queryset) -> None:
        self._apply_bulk_billing_status(
            request, queryset, School.BillingStatus.SUSPENDED, "Suspended"
        )

    @admin.action(description="Seed default RBAC roles for selected schools")
    def seed_default_rbac_roles(self, request, queryset) -> None:
        count = 0
        for school in queryset:
            seed_default_roles(school)
            count += 1
        self.message_user(request, f"Seeded default RBAC roles for {count} school(s).")

    @admin.display(description="Staff Roster")
    def roster_actions(self, obj: School) -> str:
        roster_url = f"{reverse('admin:rbac_schoolmember_roster_table')}?school={obj.id}"
        import_url = f"{reverse('admin:rbac_schoolmember_import_roster')}?school={obj.id}"
        return format_html(
            '<a href="{}" class="text-primary-600 dark:text-primary-400 font-medium '
            'hover:underline">View Roster</a>'
            " &middot; "
            '<a href="{}" class="text-base-600 dark:text-base-300 hover:underline">Import</a>',
            roster_url,
            import_url,
        )

    def save_formset(self, request, form, formset, change: bool) -> None:
        super().save_formset(request, form, formset, change)
        if isinstance(form.instance, School):
            invalidate_school_domains_cache(form.instance)

    def delete_model(self, request, obj: School) -> None:
        domains = list(obj.domains.values_list("domain", flat=True))
        super().delete_model(request, obj)
        invalidate_domain_cache(domains)


@admin.register(SchoolDomain)
class SchoolDomainAdmin(ModelAdmin):
    list_display = ("domain", "school", "is_primary", "is_verified", "created_at")
    list_filter_submit = True
    list_filter = (("school", AutocompleteSelectFilter), "is_primary", "is_verified")
    list_select_related = ("school",)
    list_per_page = 50
    autocomplete_fields = ("school",)
    search_fields = ("domain", "school__name")

    def save_model(self, request, obj: SchoolDomain, form, change: bool) -> None:
        super().save_model(request, obj, form, change)
        invalidate_domain_cache([obj.domain])

    def delete_model(self, request, obj: SchoolDomain) -> None:
        domain = obj.domain
        super().delete_model(request, obj)
        invalidate_domain_cache([domain])


@admin.register(Division)
class DivisionAdmin(ModelAdmin):
    list_display = ("name", "school", "is_active")
    list_filter_submit = True
    list_filter = (("school", AutocompleteSelectFilter), "is_active")
    list_select_related = ("school",)
    list_per_page = 50
    autocomplete_fields = ("school",)
    search_fields = ("name", "school__name")


@admin.register(Department)
class DepartmentAdmin(ModelAdmin):
    list_display = ("name", "school", "is_active")
    list_filter_submit = True
    list_filter = (("school", AutocompleteSelectFilter), "is_active")
    list_select_related = ("school",)
    list_per_page = 50
    autocomplete_fields = ("school",)
    search_fields = ("name", "school__name")


@admin.register(AcademicTerm)
class AcademicTermAdmin(ModelAdmin):
    list_display = ("name", "school", "start_date", "end_date", "is_current", "is_active")
    list_filter_submit = True
    list_filter = (("school", AutocompleteSelectFilter), "is_current", "is_active")
    list_select_related = ("school",)
    list_per_page = 50
    autocomplete_fields = ("school",)
    search_fields = ("name", "school__name")


@admin.register(PlatformBillingProfile)
class PlatformBillingProfileAdmin(ModelAdmin):
    readonly_fields = ("updated_at",)
    fieldsets = (
        (
            "Issuer Identity & Contacts",
            {
                "fields": (
                    "company_name",
                    "logo",
                    "billing_email",
                    "support_email",
                    "mailing_address",
                )
            },
        ),
        (
            "Remittance & Invoice Footer",
            {
                "fields": (
                    "payment_instructions",
                    "invoice_footer_note",
                    "updated_at",
                )
            },
        ),
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return not PlatformBillingProfile.objects.exists()

    def has_delete_permission(
        self,
        request: HttpRequest,
        obj: PlatformBillingProfile | None = None,
    ) -> bool:
        return False

    def changelist_view(self, request: HttpRequest, extra_context=None):
        profile = PlatformBillingProfile.load()
        change_url = reverse(
            "admin:schools_platformbillingprofile_change",
            args=[profile.pk],
        )
        return redirect(change_url)


class SchoolInvoiceAdminForm(forms.ModelForm):
    class Meta:
        model = SchoolInvoice
        fields = "__all__"
        help_texts = {
            "invoice_number": "Leave blank to auto-assign PD-YYYY-NNNN on save.",
            "line_items": (
                'JSON list of [{"description": "...", "quantity": 1, '
                '"unit_price_cents": 450000}]. Automatically computes amount_cents when set.'
            ),
            "amount_cents": (
                "Amount in cents (e.g. 450000 = $4,500.00). "
                "Auto-computed from line_items if present."
            ),
        }

    def clean_line_items(self):
        raw = self.cleaned_data.get("line_items")
        try:
            normalized, _ = normalize_invoice_line_items(raw)
        except RuleViolation as exc:
            raise ValidationError(exc.message) from exc
        return normalized


@admin.register(SchoolInvoice)
class SchoolInvoiceAdmin(ModelAdmin):
    form = SchoolInvoiceAdminForm
    list_display = (
        "invoice_number_display",
        "school",
        "title",
        "formatted_amount",
        "status_badge",
        "issued_date",
        "due_date",
        "download_pdf_link",
    )
    list_filter_submit = True
    list_filter = (
        ("school", AutocompleteSelectFilter),
        "status",
        "payment_method",
        "issued_date",
        "due_date",
    )
    list_select_related = ("school",)
    list_per_page = 50
    autocomplete_fields = ("school",)
    search_fields = (
        "invoice_number",
        "po_number",
        "title",
        "school__name",
        "payment_reference",
    )
    readonly_fields = ("created_at", "updated_at")
    actions = ("mark_paid_and_activate_school",)

    fieldsets = (
        (
            "Invoice Header",
            {
                "fields": (
                    "school",
                    "invoice_number",
                    "po_number",
                    "title",
                    "status",
                )
            },
        ),
        (
            "Service Period & Dates",
            {
                "fields": (
                    "issued_date",
                    "due_date",
                    "period_start",
                    "period_end",
                )
            },
        ),
        (
            "Line Items & Totals",
            {
                "fields": (
                    "line_items",
                    "amount_cents",
                    "currency",
                )
            },
        ),
        (
            "Payment & Notes",
            {
                "fields": (
                    "payment_method",
                    "payment_reference",
                    "paid_at",
                    "notes",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    def save_model(self, request: HttpRequest, obj: SchoolInvoice, form, change: bool) -> None:
        save_school_invoice(invoice=obj)

    @admin.display(description="Invoice #", ordering="invoice_number")
    def invoice_number_display(self, obj: SchoolInvoice) -> str:
        return obj.invoice_number or "DRAFT"

    @admin.display(description="Amount", ordering="amount_cents")
    def formatted_amount(self, obj: SchoolInvoice) -> str:
        return format_cents(obj.amount_cents, obj.currency)

    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj: SchoolInvoice) -> str:
        palette = {
            SchoolInvoice.Status.PAID: (
                "bg-emerald-100 text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300"
            ),
            SchoolInvoice.Status.SENT: (
                "bg-sky-100 text-sky-800 dark:bg-sky-500/20 dark:text-sky-300"
            ),
            SchoolInvoice.Status.OVERDUE: (
                "bg-rose-100 text-rose-800 dark:bg-rose-500/20 dark:text-rose-300"
            ),
            SchoolInvoice.Status.VOID: (
                "bg-base-200 text-base-700 dark:bg-base-700 dark:text-base-300"
            ),
            SchoolInvoice.Status.DRAFT: (
                "bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300"
            ),
        }
        classes = palette.get(obj.status, "bg-base-100 text-base-700")
        return format_html(
            '<span class="inline-flex items-center rounded-full px-2.5 py-0.5 '
            'text-xs font-semibold {}">{}</span>',
            classes,
            obj.get_status_display(),
        )

    @admin.display(description="Invoice PDF")
    def download_pdf_link(self, obj: SchoolInvoice) -> str:
        if not obj.pk:
            return "—"
        pdf_url = reverse("admin:schools_schoolinvoice_download_pdf", args=[obj.pk])
        return format_html(
            '<a href="{}" class="text-primary-600 dark:text-primary-400 font-medium '
            'hover:underline">Download PDF</a>',
            pdf_url,
        )

    def get_urls(self):
        custom_urls = [
            path(
                "<uuid:invoice_id>/pdf/",
                self.admin_site.admin_view(self.download_invoice_pdf_view),
                name="schools_schoolinvoice_download_pdf",
            ),
        ]
        return custom_urls + super().get_urls()

    def download_invoice_pdf_view(self, request: HttpRequest, invoice_id: UUID) -> HttpResponse:
        invoice = get_object_or_404(
            SchoolInvoice.objects.select_related("school"),
            pk=invoice_id,
        )
        pdf_bytes = render_invoice_pdf(invoice=invoice)
        filename = f"{invoice.invoice_number or f'invoice-{invoice.pk}'}.pdf"
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    @admin.action(description="Mark Paid & Activate School")
    def mark_paid_and_activate_school(self, request: HttpRequest, queryset) -> None:
        count = 0
        for invoice in queryset.select_related("school"):
            mark_invoice_paid_and_activate(invoice=invoice, actor=request.user)
            count += 1
        self.message_user(
            request,
            f"Marked {count} invoice(s) as PAID and activated their school(s).",
        )


@admin.register(BillingAuditLog)
class BillingAuditLogAdmin(ModelAdmin):
    list_display = (
        "created_at",
        "school",
        "action",
        "old_status",
        "new_status",
        "invoice",
        "actor",
        "reason",
    )
    list_filter_submit = True
    list_filter = (
        ("school", AutocompleteSelectFilter),
        "action",
        "new_status",
    )
    list_select_related = ("school", "invoice", "actor")
    list_per_page = 50
    search_fields = (
        "school__name",
        "reason",
        "invoice__invoice_number",
        "actor__email",
        "actor__username",
    )
    readonly_fields = (
        "id",
        "school",
        "actor",
        "action",
        "old_status",
        "new_status",
        "reason",
        "invoice",
        "created_at",
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(
        self,
        request: HttpRequest,
        obj: BillingAuditLog | None = None,
    ) -> bool:
        return False

    def has_delete_permission(
        self,
        request: HttpRequest,
        obj: BillingAuditLog | None = None,
    ) -> bool:
        return False
