from django import forms
from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.widgets import UnfoldAdminTextInputWidget, UnfoldBooleanSwitchWidget

from apps.rbac.models import (
    DEFAULT_MODULE_PERMISSIONS,
    Role,
    RoleColumnPolicy,
    SchoolMember,
)

MODULE_PERMISSION_LABELS: dict[str, str] = {
    "insights": "Insights (Survey analytics, pivots, trends)",
    "takeaways": "Takeaways (Reflections & supervisor tagging)",
    "support_feedback": "Support & Feedback",
    "goals": "Goal Planner",
    "pd_log": "PD Activity Log & Budgets",
    "observations": "Classroom Observations",
    "peer_feedback": "Peer & 360 Feedback",
    "raw_responses": "Raw Responses Explorer",
    "edit_raw_responses": "Edit Raw Responses (Audit logged)",
    "export_csv": "Export CSV Data",
    "admin_setup": "Admin Setup & Imports",
    "manage_roles": "Manage Roles & Table Policies",
    "manage_roster": "Manage Staff Roster",
}


class RoleAdminForm(forms.ModelForm):
    perm_insights = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["insights"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_takeaways = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["takeaways"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_support_feedback = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["support_feedback"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_goals = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["goals"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_pd_log = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["pd_log"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_observations = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["observations"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_peer_feedback = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["peer_feedback"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_raw_responses = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["raw_responses"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_edit_raw_responses = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["edit_raw_responses"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_export_csv = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["export_csv"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_admin_setup = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["admin_setup"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_manage_roles = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["manage_roles"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_manage_roster = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["manage_roster"],
        widget=UnfoldBooleanSwitchWidget(),
    )

    class Meta:
        model = Role
        exclude = ("module_permissions",)

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        current = (
            self.instance.module_permissions
            if self.instance and isinstance(self.instance.module_permissions, dict)
            else {}
        )
        for key, default_val in DEFAULT_MODULE_PERMISSIONS.items():
            self.fields[f"perm_{key}"].initial = current.get(key, default_val)

    def save(self, commit: bool = True) -> Role:
        role: Role = super().save(commit=False)
        merged = dict(role.module_permissions) if isinstance(role.module_permissions, dict) else {}
        for key in DEFAULT_MODULE_PERMISSIONS:
            merged[key] = bool(self.cleaned_data.get(f"perm_{key}", False))
        role.module_permissions = merged
        if commit:
            role.save()
            self.save_m2m()
        return role


class RoleColumnPolicyAdminForm(forms.ModelForm):
    hidden_columns_text = forms.CharField(
        required=False,
        label="Hidden columns",
        help_text="Comma-separated column keys stripped server-side (e.g. student_external_id).",
        widget=UnfoldAdminTextInputWidget(attrs={"placeholder": "student_external_id, timestamp"}),
    )

    class Meta:
        model = RoleColumnPolicy
        exclude = ("hidden_columns",)

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        existing = (
            self.instance.hidden_columns
            if self.instance and isinstance(self.instance.hidden_columns, list)
            else []
        )
        self.fields["hidden_columns_text"].initial = ", ".join(existing)

    def save(self, commit: bool = True) -> RoleColumnPolicy:
        policy: RoleColumnPolicy = super().save(commit=False)
        raw = self.cleaned_data.get("hidden_columns_text", "")
        parsed = []
        for item in raw.split(","):
            cleaned = item.strip()
            if cleaned and cleaned not in parsed:
                parsed.append(cleaned)
        policy.hidden_columns = parsed
        if commit:
            policy.save()
            self.save_m2m()
        return policy


class RoleColumnPolicyInline(TabularInline):
    model = RoleColumnPolicy
    form = RoleColumnPolicyAdminForm
    extra = 0
    fields = ("dataset_key", "hide_table", "hidden_columns_text", "hidden_row_rules")


@admin.register(Role)
class RoleAdmin(ModelAdmin):
    form = RoleAdminForm
    list_display = (
        "name",
        "school",
        "data_scope",
        "mask_teacher_names",
        "is_system_default",
        "sort_order",
    )
    list_filter = ("school", "data_scope", "mask_teacher_names", "is_system_default")
    search_fields = ("name", "slug", "school__name")
    prepopulated_fields = {"slug": ("name",)}
    inlines = (RoleColumnPolicyInline,)

    fieldsets = (
        (
            "Role Identity",
            {
                "fields": (
                    "school",
                    "name",
                    "slug",
                    "description",
                    "sort_order",
                    "is_system_default",
                )
            },
        ),
        (
            "Scope & Privacy",
            {"fields": ("data_scope", "mask_teacher_names")},
        ),
        (
            "Module Permissions",
            {"fields": tuple(f"perm_{key}" for key in DEFAULT_MODULE_PERMISSIONS)},
        ),
    )

    def save_formset(self, request, form, formset, change: bool) -> None:
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, RoleColumnPolicy) and isinstance(form.instance, Role):
                obj.school = form.instance.school
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()


@admin.register(RoleColumnPolicy)
class RoleColumnPolicyAdmin(ModelAdmin):
    form = RoleColumnPolicyAdminForm
    list_display = ("role", "school", "dataset_key", "hide_table", "hidden_columns_summary")
    list_filter = ("school", "hide_table", "dataset_key")
    search_fields = ("role__name", "school__name", "dataset_key")
    fields = (
        "school",
        "role",
        "dataset_key",
        "hide_table",
        "hidden_columns_text",
        "hidden_row_rules",
    )

    @admin.display(description="Hidden columns")
    def hidden_columns_summary(self, obj: RoleColumnPolicy) -> str:
        return ", ".join(obj.hidden_columns) if obj.hidden_columns else "—"


@admin.register(SchoolMember)
class SchoolMemberAdmin(ModelAdmin):
    list_display = ("email", "full_name", "school", "role", "division", "department", "is_active")
    list_filter = ("school", "role", "division", "department", "is_active")
    search_fields = ("email", "full_name", "school__name", "role__name")
    fields = ("school", "email", "full_name", "role", "division", "department", "user", "is_active")
