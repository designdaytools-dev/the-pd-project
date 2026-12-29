from datetime import timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import available_timezones

from django import forms
from django.contrib import admin
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import AutocompleteSelectFilter
from unfold.widgets import (
    UnfoldAdminIntegerFieldWidget,
    UnfoldAdminSelect2Widget,
    UnfoldAdminTextInputWidget,
    UnfoldBooleanSwitchWidget,
)

from apps.rbac.services import seed_default_roles
from apps.schools.billing_services import (
    generate_renewal_invoice_for_school,
    is_school_automation_enabled,
    mark_invoice_paid_and_activate,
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
    annual_price_dollars = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        label="Annual Contract Price (USD $)",
        help_text="Used by 1-click renewal invoice generation & automated billing (e.g. 4500.00).",
        widget=UnfoldAdminTextInputWidget(attrs={"placeholder": "4500.00"}),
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
        exclude = ("feature_flags", "allowed_email_domains", "annual_price_cents")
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
        if self.instance and self.instance.pk and self.instance.annual_price_cents:
            self.fields["annual_price_dollars"].initial = (
                Decimal(self.instance.annual_price_cents) / Decimal(100)
            ).quantize(Decimal("0.01"))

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
        price_dollars = self.cleaned_data.get("annual_price_dollars")
        school.annual_price_cents = (
            int((price_dollars * Decimal(100)).quantize(Decimal("1")))
            if price_dollars is not None
            else 0
        )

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
        "automation_badge",
        "annual_price_display",
        "subscription_ends_at",
        "onboarding_status",
        "is_active",
        "roster_actions",
    )
    list_filter = (
        "billing_status",
        "billing_automation_mode",
        "is_active",
        "engine_version",
        "onboarding_status",
        "sso_provider",
    )
    search_fields = ("name", "slug", "domains__domain", "billing_contact_email")
    prepopulated_fields = {"slug": ("name",)}
    inlines = (SchoolDomainInline,)
    actions = (
        "generate_renewal_invoices",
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
                    "billing_automation_mode",
                    "plan_name",
                    "annual_price_dollars",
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

    @admin.display(description="Billing Mode")
    def automation_badge(self, obj: School) -> str:
        is_auto = is_school_automation_enabled(obj)
        label = "Automated" if is_auto else "Manual"
        classes = (
            "bg-primary-100 text-primary-800 dark:bg-primary-500/20 dark:text-primary-300"
            if is_auto
            else "bg-base-200 text-base-700 dark:bg-base-700 dark:text-base-300"
        )
        return format_html(
            '<span class="inline-flex items-center rounded-full px-2 py-0.5 '
            'text-xs font-medium {}">{}</span>',
            classes,
            label,
        )

    @admin.display(description="Annual Price", ordering="annual_price_cents")
    def annual_price_display(self, obj: School) -> str:
        return format_cents(obj.annual_price_cents) if obj.annual_price_cents else "—"

    @admin.action(description="Generate Renewal Invoice (1-click)")
    def generate_renewal_invoices(self, request: HttpRequest, queryset) -> None:
        created = []
        for school in queryset:
            inv = generate_renewal_invoice_for_school(school=school, actor=request.user)
            created.append(f"{inv.invoice_number} ({school.name})")
        self.message_user(
            request,
            f"Generated {len(created)} invoice(s): {', '.join(created)}.",
        )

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


class PlatformBillingProfileAdminForm(forms.ModelForm):
    billing_automation_enabled = forms.BooleanField(
        required=False,
        label="Automated Billing Mode (ON = Automated, OFF = Manual)",
        help_text=(
            "Toggle OFF for manual-only billing. Toggle ON to let daily Celery Beat "
            "auto-issue renewal invoices, mark overdue invoices, and update school status."
        ),
        widget=UnfoldBooleanSwitchWidget(),
    )

    class Meta:
        model = PlatformBillingProfile
        fields = "__all__"
        help_texts = {
            "default_payment_terms_days": "Default Net payment terms in days (e.g. 30 = Net 30).",
            "renewal_invoice_lead_days": (
                "Days before subscription_ends_at to auto-generate renewal invoices when Automated."
            ),
            "read_only_grace_days": (
                "Days past due before auto-switching to Read-Only (0 = keep Read-Only manual)."
            ),
            "suspend_grace_days": (
                "Days past due before auto-suspending a school (0 = keep Suspend manual)."
            ),
        }


@admin.register(PlatformBillingProfile)
class PlatformBillingProfileAdmin(ModelAdmin):
    form = PlatformBillingProfileAdminForm
    readonly_fields = ("updated_at",)
    fieldsets = (
        (
            "Billing Mode (Manual vs. Automated)",
            {
                "fields": (
                    "billing_automation_enabled",
                    "default_payment_terms_days",
                    "renewal_invoice_lead_days",
                    "read_only_grace_days",
                    "suspend_grace_days",
                )
            },
        ),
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


def _dollar_input(placeholder: str) -> UnfoldAdminTextInputWidget:
    return UnfoldAdminTextInputWidget(attrs={"placeholder": placeholder})


class SchoolInvoiceAdminForm(forms.ModelForm):
    amount_dollars = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        label="Flat Amount (USD $)",
        help_text=(
            "Enter dollars directly (e.g. 4500.00). Automatically overridden if you "
            "fill any itemized row below."
        ),
        widget=_dollar_input("4500.00"),
    )
    item_1_description = forms.CharField(
        required=False,
        label="Line 1 — Description",
        widget=_dollar_input("Annual School Platform License"),
    )
    item_1_qty = forms.IntegerField(
        required=False,
        min_value=1,
        initial=1,
        label="Qty",
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    item_1_price = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        label="Unit Price ($)",
        widget=_dollar_input("4500.00"),
    )
    item_2_description = forms.CharField(
        required=False,
        label="Line 2 — Description",
        widget=_dollar_input("Optional add-on (e.g. Onboarding Package)"),
    )
    item_2_qty = forms.IntegerField(
        required=False,
        min_value=1,
        initial=1,
        label="Qty",
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    item_2_price = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        label="Unit Price ($)",
        widget=_dollar_input("750.00"),
    )
    item_3_description = forms.CharField(
        required=False,
        label="Line 3 — Description",
        widget=_dollar_input("Optional line item"),
    )
    item_3_qty = forms.IntegerField(
        required=False,
        min_value=1,
        initial=1,
        label="Qty",
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    item_3_price = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        label="Unit Price ($)",
        widget=_dollar_input("0.00"),
    )
    item_4_description = forms.CharField(
        required=False,
        label="Line 4 — Description",
        widget=_dollar_input("Optional line item"),
    )
    item_4_qty = forms.IntegerField(
        required=False,
        min_value=1,
        initial=1,
        label="Qty",
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    item_4_price = forms.DecimalField(
        required=False,
        min_value=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        label="Unit Price ($)",
        widget=_dollar_input("0.00"),
    )

    class Meta:
        model = SchoolInvoice
        exclude = ("line_items", "amount_cents")
        help_texts = {
            "invoice_number": "Leave blank — auto-assigned as PD-YYYY-NNNN on save.",
        }

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["amount_dollars"].initial = (
                Decimal(self.instance.amount_cents) / Decimal(100)
            ).quantize(Decimal("0.01"))
            existing_items = (
                self.instance.line_items if isinstance(self.instance.line_items, list) else []
            )
            for idx, item in enumerate(existing_items[:4], start=1):
                if not isinstance(item, dict):
                    continue
                self.fields[f"item_{idx}_description"].initial = item.get("description", "")
                self.fields[f"item_{idx}_qty"].initial = int(item.get("quantity", 1))
                unit_cents = int(item.get("unit_price_cents", 0))
                self.fields[f"item_{idx}_price"].initial = (
                    Decimal(unit_cents) / Decimal(100)
                ).quantize(Decimal("0.01"))
        else:
            today = timezone.localdate()
            profile = PlatformBillingProfile.load()
            terms_days = int(profile.default_payment_terms_days or 30)
            try:
                next_year = today.replace(year=today.year + 1) - timedelta(days=1)
            except ValueError:
                next_year = today.replace(year=today.year + 1, day=28) - timedelta(days=1)
            self.fields["title"].initial = f"{today.year}–{today.year + 1} Annual School License"
            self.fields["status"].initial = SchoolInvoice.Status.SENT
            self.fields["issued_date"].initial = today
            self.fields["due_date"].initial = today + timedelta(days=terms_days)
            self.fields["period_start"].initial = today
            self.fields["period_end"].initial = next_year

    def save(self, commit: bool = True) -> SchoolInvoice:
        invoice: SchoolInvoice = super().save(commit=False)
        items: list[dict] = []
        for idx in range(1, 5):
            desc = (self.cleaned_data.get(f"item_{idx}_description") or "").strip()
            if not desc:
                continue
            qty = int(self.cleaned_data.get(f"item_{idx}_qty") or 1)
            price = self.cleaned_data.get(f"item_{idx}_price") or Decimal("0.00")
            unit_cents = int((price * Decimal(100)).quantize(Decimal("1")))
            items.append(
                {
                    "description": desc,
                    "quantity": qty,
                    "unit_price_cents": unit_cents,
                }
            )
        invoice.line_items = items
        if items:
            invoice.amount_cents = sum(i["quantity"] * i["unit_price_cents"] for i in items)
        else:
            flat_dollars = self.cleaned_data.get("amount_dollars")
            if flat_dollars is not None:
                invoice.amount_cents = int((flat_dollars * Decimal(100)).quantize(Decimal("1")))
            elif invoice.school_id and invoice.school.annual_price_cents and not invoice.pk:
                invoice.amount_cents = invoice.school.annual_price_cents
            else:
                invoice.amount_cents = 0
        if commit:
            save_school_invoice(invoice=invoice)
            self.save_m2m()
        return invoice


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
            "Quick Invoice Setup (Pick School & Amount)",
            {
                "fields": (
                    "school",
                    "amount_dollars",
                    "po_number",
                    "status",
                    "title",
                )
            },
        ),
        (
            "Itemized Line Items (Optional — Auto-Totals in USD $)",
            {
                "fields": (
                    ("item_1_description", "item_1_qty", "item_1_price"),
                    ("item_2_description", "item_2_qty", "item_2_price"),
                    ("item_3_description", "item_3_qty", "item_3_price"),
                    ("item_4_description", "item_4_qty", "item_4_price"),
                )
            },
        ),
        (
            "Dates & Notes (Auto-Filled)",
            {
                "fields": (
                    ("issued_date", "due_date"),
                    ("period_start", "period_end"),
                    "notes",
                )
            },
        ),
        (
            "Payment & Invoice Metadata",
            {
                "classes": ("collapse",),
                "fields": (
                    "invoice_number",
                    "currency",
                    "payment_method",
                    "payment_reference",
                    "paid_at",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    def save_model(self, request: HttpRequest, obj: SchoolInvoice, form, change: bool) -> None:
        save_school_invoice(invoice=obj, actor=request.user)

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
