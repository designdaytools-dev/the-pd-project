import base64
import uuid

from django import forms
from django.contrib import admin, messages
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import path, reverse
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import AutocompleteSelectFilter
from unfold.widgets import UnfoldAdminTextInputWidget, UnfoldBooleanSwitchWidget

from apps.rbac.models import (
    DEFAULT_MODULE_PERMISSIONS,
    Role,
    RoleColumnPolicy,
    SchoolMember,
)
from apps.rbac.roster_import import (
    CORE_ROSTER_FIELDS,
    commit_roster_import,
    preview_roster_import,
)
from apps.rbac.selectors import get_roster_extra_columns, get_school_roster_members
from apps.schools.models import School
from common.errors import RuleViolation

ROSTER_IMPORT_CACHE_PREFIX = "roster:import:preview:"
ROSTER_IMPORT_CACHE_TTL = 900

CORE_FIELD_LABELS: dict[str, tuple[str, bool]] = {
    "email": ("Email Address", True),
    "full_name": ("Full Name", False),
    "role": ("Role (defaults to Teacher if blank)", False),
    "division": ("Division", False),
    "department": ("Department", False),
    "supervisor_email": ("Supervisor Email", False),
    "is_active": ("Active Status", False),
}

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
    "admin_setup": "Admin Setup & School Branding",
    "manage_roles": "Manage Roles & Table Policies",
    "manage_roster": "Manage Staff Roster",
    "manage_access_codes": "Generate & Manage Backup Access Codes",
    "import_surveys": "Import Survey Datasets & Map Indices",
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
    perm_manage_access_codes = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["manage_access_codes"],
        widget=UnfoldBooleanSwitchWidget(),
    )
    perm_import_surveys = forms.BooleanField(
        required=False,
        label=MODULE_PERMISSION_LABELS["import_surveys"],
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
    list_filter_submit = True
    list_filter = (
        ("school", AutocompleteSelectFilter),
        "data_scope",
        "mask_teacher_names",
        "is_system_default",
    )
    list_select_related = ("school",)
    list_per_page = 50
    autocomplete_fields = ("school",)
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
    list_filter_submit = True
    list_filter = (
        ("school", AutocompleteSelectFilter),
        ("role", AutocompleteSelectFilter),
        "hide_table",
        "dataset_key",
    )
    list_select_related = ("school", "role")
    list_per_page = 50
    autocomplete_fields = ("school", "role")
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
    list_display = (
        "email",
        "full_name",
        "school",
        "role",
        "division",
        "department",
        "supervisor",
        "is_active",
    )
    list_filter_submit = True
    list_filter = (
        ("school", AutocompleteSelectFilter),
        ("role", AutocompleteSelectFilter),
        ("division", AutocompleteSelectFilter),
        ("department", AutocompleteSelectFilter),
        "is_active",
    )
    list_select_related = ("school", "role", "division", "department", "supervisor")
    list_per_page = 50
    search_fields = ("email", "full_name", "school__name", "role__name")
    autocomplete_fields = ("school", "role", "division", "department", "supervisor", "user")
    fields = (
        "school",
        "email",
        "full_name",
        "role",
        "division",
        "department",
        "supervisor",
        "extra_attributes",
        "user",
        "is_active",
    )

    def get_urls(self):
        custom = [
            path(
                "roster-table/",
                self.admin_site.admin_view(self.roster_table_view),
                name="rbac_schoolmember_roster_table",
            ),
            path(
                "import-roster/",
                self.admin_site.admin_view(self.import_roster_view),
                name="rbac_schoolmember_import_roster",
            ),
            path(
                "school-search/",
                self.admin_site.admin_view(self.school_search_view),
                name="rbac_schoolmember_school_search",
            ),
        ]
        return custom + super().get_urls()

    def school_search_view(self, request: HttpRequest) -> JsonResponse:
        q = (request.GET.get("q") or "").strip()
        qs = School.objects.order_by("name")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(slug__icontains=q))
        results = [{"id": str(s.id), "name": s.name, "slug": s.slug} for s in qs[:20]]
        return JsonResponse({"results": results})

    def _resolve_selected_school(self, request: HttpRequest) -> School | None:
        school_id = (request.POST.get("school_id") or request.GET.get("school") or "").strip()
        if not school_id:
            return None
        try:
            return School.objects.filter(pk=school_id).first()
        except ValueError:
            return None

    def _recent_schools(self, selected_school: School | None) -> list[School]:
        schools = list(School.objects.order_by("name")[:25])
        if selected_school is not None and all(s.id != selected_school.id for s in schools):
            schools.insert(0, selected_school)
        return schools

    def roster_table_view(self, request: HttpRequest) -> HttpResponse:
        selected_school = self._resolve_selected_school(request)
        schools = self._recent_schools(selected_school)
        search_query = (request.GET.get("q") or "").strip()
        extra_columns: list[str] = []
        rows: list[dict[str, object]] = []
        total_count = 0
        active_count = 0
        page_obj = None

        if selected_school is not None:
            extra_columns = list(get_roster_extra_columns(selected_school))
            base_qs = get_school_roster_members(school_id=selected_school.id)
            total_count = base_qs.count()
            active_count = base_qs.filter(is_active=True).count()
            filtered_qs = base_qs
            if search_query:
                filtered_qs = filtered_qs.filter(
                    Q(email__icontains=search_query)
                    | Q(full_name__icontains=search_query)
                    | Q(role__name__icontains=search_query)
                    | Q(division__name__icontains=search_query)
                    | Q(department__name__icontains=search_query)
                    | Q(supervisor__email__icontains=search_query)
                )

            paginator = Paginator(filtered_qs, 50)
            page_obj = paginator.get_page(request.GET.get("page") or 1)
            page_members = list(page_obj.object_list)

            for member in page_members:
                attrs = member.extra_attributes if isinstance(member.extra_attributes, dict) else {}
                for key in attrs:
                    if key not in extra_columns:
                        extra_columns.append(key)
            for member in page_members:
                attrs = member.extra_attributes if isinstance(member.extra_attributes, dict) else {}
                extra_vals = [attrs.get(col, "") for col in extra_columns]
                rows.append({"member": member, "extra_values": extra_vals})

        context = {
            **self.admin_site.each_context(request),
            "title": "Staff Roster",
            "schools": schools,
            "has_schools": School.objects.exists(),
            "selected_school": selected_school,
            "search_query": search_query,
            "total_count": total_count,
            "active_count": active_count,
            "extra_columns": extra_columns,
            "rows": rows,
            "page_obj": page_obj,
            "import_url": reverse("admin:rbac_schoolmember_import_roster"),
            "school_search_url": reverse("admin:rbac_schoolmember_school_search"),
        }
        return render(request, "admin/rbac/schoolmember/roster_table.html", context)

    def import_roster_view(self, request: HttpRequest) -> HttpResponse:
        selected_school = self._resolve_selected_school(request)
        schools = self._recent_schools(selected_school)
        preview: dict[str, object] | None = None
        import_token = ""
        error_message = ""

        if request.method == "POST":
            step = request.POST.get("step", "upload")
            if selected_school is None:
                error_message = "Please select a school first."
            elif step == "upload":
                uploaded = request.FILES.get("roster_file")
                if uploaded is None:
                    error_message = "Please choose a .csv or .xlsx file to upload."
                else:
                    file_bytes = uploaded.read()
                    filename = uploaded.name or ""
                    try:
                        preview = preview_roster_import(
                            school=selected_school,
                            file_bytes=file_bytes,
                            filename=filename,
                        )
                    except RuleViolation as exc:
                        error_message = exc.message
                    else:
                        import_token = uuid.uuid4().hex
                        cache.set(
                            f"{ROSTER_IMPORT_CACHE_PREFIX}{import_token}",
                            {
                                "school_id": str(selected_school.id),
                                "filename": filename,
                                "file_b64": base64.b64encode(file_bytes).decode("ascii"),
                            },
                            timeout=ROSTER_IMPORT_CACHE_TTL,
                        )
            elif step in {"preview", "commit"}:
                import_token = request.POST.get("import_token", "").strip()
                cache_key = f"{ROSTER_IMPORT_CACHE_PREFIX}{import_token}"
                cached = cache.get(cache_key) if import_token else None
                if not isinstance(cached, dict) or cached.get("school_id") != str(
                    selected_school.id
                ):
                    error_message = (
                        "Import preview expired or already committed. Please upload the file again."
                    )
                    import_token = ""
                else:
                    file_bytes = base64.b64decode(cached["file_b64"])
                    filename = cached["filename"]
                    mapping = {
                        field: (request.POST.get(f"map_{field}") or None)
                        for field in CORE_ROSTER_FIELDS
                    }
                    try:
                        if step == "preview":
                            preview = preview_roster_import(
                                school=selected_school,
                                file_bytes=file_bytes,
                                filename=filename,
                                column_mapping=mapping,
                            )
                        else:
                            result = commit_roster_import(
                                school=selected_school,
                                file_bytes=file_bytes,
                                filename=filename,
                                column_mapping=mapping,
                            )
                            cache.delete(cache_key)
                            messages.success(
                                request,
                                (
                                    f"Roster imported for {selected_school.name}: "
                                    f"{result['created']} created, {result['updated']} updated, "
                                    f"{result['skipped']} skipped, "
                                    f"{result['supervisors_linked']} supervisor(s) linked."
                                ),
                            )
                            roster_url = reverse("admin:rbac_schoolmember_roster_table")
                            return redirect(f"{roster_url}?school={selected_school.id}")
                    except RuleViolation as exc:
                        error_message = exc.message

        mapping_rows: list[dict[str, object]] = []
        if preview is not None:
            col_map = preview["column_mapping"]
            if isinstance(col_map, dict):
                mapping_rows = [
                    {
                        "field": field,
                        "label": CORE_FIELD_LABELS[field][0],
                        "required": CORE_FIELD_LABELS[field][1],
                        "selected": col_map.get(field) or "",
                    }
                    for field in CORE_ROSTER_FIELDS
                ]

        context = {
            **self.admin_site.each_context(request),
            "title": "Import Staff Roster",
            "schools": schools,
            "selected_school": selected_school,
            "preview": preview,
            "mapping_rows": mapping_rows,
            "import_token": import_token,
            "error_message": error_message,
            "roster_url": reverse("admin:rbac_schoolmember_roster_table"),
            "school_search_url": reverse("admin:rbac_schoolmember_school_search"),
        }
        return render(request, "admin/rbac/schoolmember/import_roster.html", context)
