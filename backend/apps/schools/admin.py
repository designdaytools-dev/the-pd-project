from zoneinfo import available_timezones

from django import forms
from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import AutocompleteSelectFilter
from unfold.widgets import (
    UnfoldAdminSelect2Widget,
    UnfoldAdminTextInputWidget,
    UnfoldBooleanSwitchWidget,
)

from apps.rbac.services import seed_default_roles
from apps.schools.models import (
    DEFAULT_FEATURE_FLAGS,
    AcademicTerm,
    Department,
    Division,
    School,
    SchoolDomain,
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
        "engine_version",
        "onboarding_status",
        "sso_provider",
        "is_active",
        "roster_actions",
        "created_at",
    )
    list_filter = ("is_active", "engine_version", "onboarding_status", "sso_provider")
    search_fields = ("name", "slug", "domains__domain")
    prepopulated_fields = {"slug": ("name",)}
    inlines = (SchoolDomainInline,)
    actions = ("seed_default_rbac_roles",)

    fieldsets = (
        (
            "School Identity",
            {"fields": ("name", "slug", "logo", "timezone", "is_active", "onboarding_status")},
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
        super().save_model(request, obj, form, change)
        if not change:
            seed_default_roles(obj)
        invalidate_school_domains_cache(obj)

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
