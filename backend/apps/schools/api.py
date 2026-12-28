from uuid import UUID

from django.http import HttpRequest
from django.middleware.csrf import get_token
from ninja import Router
from ninja.security import django_auth

from apps.accounts.selectors import resolve_session_member
from apps.rbac.permissions import has_module_access
from apps.schools.admin_services import (
    create_academic_term,
    create_department,
    create_division,
    delete_academic_term,
    delete_department,
    delete_division,
    update_academic_term,
    update_school_settings,
)
from apps.schools.models import AcademicTerm, Department, Division, School
from apps.schools.schemas import (
    AcademicTermCreateIn,
    AcademicTermOut,
    AcademicTermUpdateIn,
    ErrorOut,
    OkOut,
    OrgUnitCreateIn,
    OrgUnitOut,
    SchoolAdminSettingsOut,
    SchoolAdminSettingsUpdateIn,
    SchoolPortalOut,
)
from common.csrf import enforce_csrf
from common.errors import RuleViolation

router = Router(tags=["schools"])
admin_router = Router(tags=["school-admin"], auth=django_auth)


@router.get("/current", response={200: SchoolPortalOut, 404: ErrorOut}, auth=None)
def get_current_school(request: HttpRequest):
    school: School | None = getattr(request, "school", None)
    if school is None:
        return 404, {
            "code": "school_not_found",
            "detail": "No active school is configured for this domain.",
        }

    get_token(request)
    logo_url = request.build_absolute_uri(school.logo.url) if school.logo else None
    return 200, {
        "id": school.id,
        "name": school.name,
        "slug": school.slug,
        "logo_url": logo_url,
        "timezone": school.timezone,
        "engine_version": school.engine_version,
        "sso_provider": school.sso_provider,
        "allow_access_code_login": school.allow_access_code_login,
    }


def _require_admin_setup(request: HttpRequest):
    member = resolve_session_member(request)
    if not has_module_access(member, "admin_setup"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    return member


def _serialize_admin_settings(request: HttpRequest, school: School) -> dict:
    logo_url = request.build_absolute_uri(school.logo.url) if school.logo else None
    domains = (
        list(school.allowed_email_domains) if isinstance(school.allowed_email_domains, list) else []
    )
    return {
        "id": school.id,
        "name": school.name,
        "slug": school.slug,
        "logo_url": logo_url,
        "timezone": school.timezone,
        "sso_provider": school.sso_provider,
        "allow_access_code_login": school.allow_access_code_login,
        "allowed_email_domains": domains,
        "divisions": list(Division.objects.filter(school=school).values("id", "name")),
        "departments": list(Department.objects.filter(school=school).values("id", "name")),
        "terms": list(
            AcademicTerm.objects.filter(school=school).values(
                "id", "name", "start_date", "end_date", "is_current"
            )
        ),
    }


@admin_router.get("/settings", response=SchoolAdminSettingsOut)
def get_admin_settings(request: HttpRequest):
    member = _require_admin_setup(request)
    return _serialize_admin_settings(request, member.school)


@admin_router.patch("/settings", response=SchoolAdminSettingsOut)
def patch_admin_settings(request: HttpRequest, payload: SchoolAdminSettingsUpdateIn):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    school = update_school_settings(
        school=member.school,
        timezone=payload.timezone,
        allow_access_code_login=payload.allow_access_code_login,
        allowed_email_domains=payload.allowed_email_domains,
    )
    return _serialize_admin_settings(request, school)


@admin_router.post("/divisions", response=OrgUnitOut)
def post_division(request: HttpRequest, payload: OrgUnitCreateIn):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    div = create_division(school=member.school, name=payload.name)
    return {"id": div.id, "name": div.name}


@admin_router.delete("/divisions/{division_id}", response=OkOut)
def del_division(request: HttpRequest, division_id: UUID):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    delete_division(school=member.school, division_id=division_id)
    return {"ok": True}


@admin_router.post("/departments", response=OrgUnitOut)
def post_department(request: HttpRequest, payload: OrgUnitCreateIn):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    dept = create_department(school=member.school, name=payload.name)
    return {"id": dept.id, "name": dept.name}


@admin_router.delete("/departments/{department_id}", response=OkOut)
def del_department(request: HttpRequest, department_id: UUID):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    delete_department(school=member.school, department_id=department_id)
    return {"ok": True}


@admin_router.post("/terms", response=AcademicTermOut)
def post_term(request: HttpRequest, payload: AcademicTermCreateIn):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    term = create_academic_term(
        school=member.school,
        name=payload.name,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_current=payload.is_current,
    )
    return {
        "id": term.id,
        "name": term.name,
        "start_date": term.start_date,
        "end_date": term.end_date,
        "is_current": term.is_current,
    }


@admin_router.patch("/terms/{term_id}", response=AcademicTermOut)
def patch_term(request: HttpRequest, term_id: UUID, payload: AcademicTermUpdateIn):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    term = update_academic_term(
        school=member.school,
        term_id=term_id,
        name=payload.name,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_current=payload.is_current,
        fields_set=set(payload.model_fields_set),
    )
    return {
        "id": term.id,
        "name": term.name,
        "start_date": term.start_date,
        "end_date": term.end_date,
        "is_current": term.is_current,
    }


@admin_router.delete("/terms/{term_id}", response=OkOut)
def del_term(request: HttpRequest, term_id: UUID):
    enforce_csrf(request)
    member = _require_admin_setup(request)
    delete_academic_term(school=member.school, term_id=term_id)
    return {"ok": True}
