import uuid

from django import forms
from django.contrib import admin, messages
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import path
from unfold.admin import ModelAdmin
from unfold.contrib.filters.admin import AutocompleteSelectFilter
from unfold.widgets import UnfoldAdminIntegerFieldWidget, UnfoldAdminSelectWidget

from apps.accounts.models import AccessCode
from apps.accounts.services import (
    ACCESS_CODE_TTL_HOURS,
    GeneratedAccessCode,
    generate_access_code,
    generate_bulk_access_codes,
)
from apps.rbac.models import SchoolMember
from apps.schools.models import School
from common.errors import RuleViolation


class GenerateAccessCodesForm(forms.Form):
    mode = forms.ChoiceField(
        choices=[("single", "Single Staff Member"), ("bulk", "All Active Staff in School")],
        initial="single",
        widget=UnfoldAdminSelectWidget(),
    )
    school = forms.ModelChoiceField(
        queryset=School.objects.filter(is_active=True),
        required=True,
        help_text="Search by school name or slug.",
        widget=forms.HiddenInput(),
    )
    member = forms.ModelChoiceField(
        queryset=SchoolMember.objects.select_related("school", "role").filter(is_active=True),
        required=False,
        help_text="Search by name or email (filtered to the selected school).",
        widget=forms.HiddenInput(),
    )
    ttl_hours = forms.IntegerField(
        min_value=1,
        max_value=168,
        initial=ACCESS_CODE_TTL_HOURS,
        label="Expiry (hours)",
        widget=UnfoldAdminIntegerFieldWidget(),
    )


@admin.register(AccessCode)
class AccessCodeAdmin(ModelAdmin):
    list_display = (
        "masked_code",
        "school",
        "member",
        "status_badge",
        "expires_at",
        "used_at",
        "created_by",
        "created_at",
    )
    list_filter = (
        ("school", AutocompleteSelectFilter),
        "used_at",
        "expires_at",
    )
    search_fields = ("code_prefix", "member__email", "member__full_name", "school__name")
    readonly_fields = (
        "id",
        "school",
        "member",
        "code_prefix",
        "code_hash",
        "expires_at",
        "used_at",
        "created_by",
        "created_at",
    )
    list_select_related = ("school", "member", "member__role", "created_by")

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    @admin.display(description="Code")
    def masked_code(self, obj: AccessCode) -> str:
        return f"{obj.code_prefix}-****"

    @admin.display(description="Status")
    def status_badge(self, obj: AccessCode) -> str:
        return obj.status.upper()

    def get_urls(self):
        custom = [
            path(
                "generate/",
                self.admin_site.admin_view(self.generate_codes_view),
                name="accounts_accesscode_generate",
            ),
            path(
                "school-search/",
                self.admin_site.admin_view(self.school_search_view),
                name="accounts_accesscode_school_search",
            ),
            path(
                "member-search/",
                self.admin_site.admin_view(self.member_search_view),
                name="accounts_accesscode_member_search",
            ),
        ]
        return custom + super().get_urls()

    def school_search_view(self, request: HttpRequest) -> JsonResponse:
        if not self.has_change_permission(request):
            return JsonResponse({"results": []}, status=403)
        query = request.GET.get("q", "").strip()
        qs = School.objects.filter(is_active=True)
        if query:
            qs = qs.filter(Q(name__icontains=query) | Q(slug__icontains=query))
        schools = qs.order_by("name")[:25]
        return JsonResponse(
            {"results": [{"id": str(s.id), "label": f"{s.name} ({s.slug})"} for s in schools]}
        )

    def member_search_view(self, request: HttpRequest) -> JsonResponse:
        if not self.has_change_permission(request):
            return JsonResponse({"results": []}, status=403)
        school_raw = request.GET.get("school_id", "").strip()
        query = request.GET.get("q", "").strip()
        qs = SchoolMember.objects.select_related("role").filter(is_active=True)
        if school_raw:
            try:
                qs = qs.filter(school_id=uuid.UUID(school_raw))
            except ValueError:
                return JsonResponse({"results": []})
        if query:
            qs = qs.filter(Q(full_name__icontains=query) | Q(email__icontains=query))
        members = qs.order_by("full_name", "email")[:25]
        results = [
            {
                "id": str(m.id),
                "label": (
                    f"{m.full_name} ({m.email}) — {m.role.name}"
                    if m.full_name
                    else f"{m.email} — {m.role.name}"
                ),
            }
            for m in members
        ]
        return JsonResponse({"results": results})

    def generate_codes_view(self, request: HttpRequest) -> HttpResponse:
        if not self.has_change_permission(request):
            messages.error(request, "You do not have permission to generate access codes.")
            return redirect("admin:accounts_accesscode_changelist")

        generated: list[GeneratedAccessCode] = []
        form = GenerateAccessCodesForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            mode = form.cleaned_data["mode"]
            school: School = form.cleaned_data["school"]
            member: SchoolMember | None = form.cleaned_data["member"]
            ttl_hours: int = form.cleaned_data["ttl_hours"]
            try:
                if mode == "single":
                    if member is None:
                        form.add_error("member", "Select a staff member for single generation.")
                    elif member.school_id != school.id:
                        form.add_error("member", "Selected member does not belong to this school.")
                    else:
                        generated = [
                            generate_access_code(
                                member=member,
                                created_by=request.user,
                                ttl_hours=ttl_hours,
                            )
                        ]
                else:
                    active_members = SchoolMember.objects.select_related("school").filter(
                        school=school, is_active=True
                    )
                    generated = generate_bulk_access_codes(
                        school=school,
                        members=active_members,
                        created_by=request.user,
                        ttl_hours=ttl_hours,
                    )
                if generated:
                    messages.success(
                        request,
                        f"Generated {len(generated)} single-use access code(s). "
                        "Copy them now — plaintext codes are never stored.",
                    )
            except RuleViolation as exc:
                messages.error(request, exc.message)

        selected_school_label = ""
        if form.is_bound and form.data.get("school"):
            try:
                s = School.objects.get(pk=uuid.UUID(str(form.data["school"])))
                selected_school_label = f"{s.name} ({s.slug})"
            except (ValueError, School.DoesNotExist):
                selected_school_label = ""

        selected_member_label = ""
        if form.is_bound and form.data.get("member"):
            try:
                m = SchoolMember.objects.select_related("role").get(
                    pk=uuid.UUID(str(form.data["member"]))
                )
                selected_member_label = (
                    f"{m.full_name} ({m.email}) — {m.role.name}"
                    if m.full_name
                    else f"{m.email} — {m.role.name}"
                )
            except (ValueError, SchoolMember.DoesNotExist):
                selected_member_label = ""

        context = {
            **self.admin_site.each_context(request),
            "title": "Generate Backup Access Codes",
            "form": form,
            "generated": generated,
            "selected_school_label": selected_school_label,
            "selected_member_label": selected_member_label,
        }
        return render(request, "admin/accounts/accesscode/generate_codes.html", context)
