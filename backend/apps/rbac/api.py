import json
from typing import Annotated, Any
from uuid import UUID

from django.db.models import Count, Q
from django.http import HttpRequest
from ninja import File, Form, Router
from ninja.files import UploadedFile
from ninja.security import django_auth

from apps.accounts.selectors import resolve_session_member
from apps.rbac.admin_services import (
    create_school_role,
    create_staff_member,
    delete_school_role,
    update_school_role,
    update_staff_member,
)
from apps.rbac.models import DEFAULT_MODULE_PERMISSIONS, Role, SchoolMember
from apps.rbac.permissions import (
    apply_table_policy,
    can_view_table,
    has_module_access,
    mask_teacher_identity,
    scope_queryset,
)
from apps.rbac.roster_import import (
    CORE_ROSTER_FIELDS,
    commit_roster_import,
    preview_roster_import,
)
from apps.rbac.schemas import (
    OkOut,
    RoleItemOut,
    RolesListOut,
    RoleWriteIn,
    RosterImportCommitOut,
    RosterImportPreviewOut,
    RosterMemberCreateIn,
    RosterMemberSingleOut,
    RosterMembersOut,
    RosterMemberUpdateIn,
    RosterOptionsOut,
)
from apps.rbac.selectors import (
    ROSTER_DATASET_KEY,
    get_effective_table_policy,
    get_roster_extra_columns,
    get_school_roster_members,
)
from apps.schools.models import DEFAULT_FEATURE_FLAGS, Department, Division
from common.csrf import enforce_csrf
from common.errors import RuleViolation

router = Router(tags=["roster"], auth=django_auth)
roles_router = Router(tags=["rbac"], auth=django_auth)


def _resolve_request_member(request: HttpRequest) -> SchoolMember:
    return resolve_session_member(request)


def _parse_column_mapping(raw: str | None) -> dict[str, str | None] | None:
    if not raw or not raw.strip():
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuleViolation(
            "column_mapping must be valid JSON.",
            code="invalid_column_mapping",
        ) from exc
    if not isinstance(parsed, dict):
        raise RuleViolation(
            "column_mapping must be a JSON object.",
            code="invalid_column_mapping",
        )
    result: dict[str, str | None] = {}
    for k, v in parsed.items():
        if not isinstance(k, str) or (v is not None and not isinstance(v, str)):
            raise RuleViolation(
                "column_mapping keys must be strings and values must be strings or null.",
                code="invalid_column_mapping",
            )
        result[k] = v
    return result


def _serialize_member_row(member: SchoolMember) -> dict[str, Any]:
    extra = member.extra_attributes if isinstance(member.extra_attributes, dict) else {}
    return {
        "id": str(member.id),
        "email": member.email,
        "full_name": member.full_name,
        "role": member.role.name,
        "division": member.division.name if member.division else "",
        "department": member.department.name if member.department else "",
        "supervisor_email": member.supervisor.email if member.supervisor else "",
        "is_active": member.is_active,
        "extra_attributes": dict(extra),
    }


@router.get("/members", response=RosterMembersOut)
def list_roster_members(
    request: HttpRequest,
    page: int = 1,
    page_size: int = 50,
    search: str | None = None,
):
    member = _resolve_request_member(request)
    if not can_view_table(member, ROSTER_DATASET_KEY):
        raise RuleViolation(
            "You do not have permission to view the roster table.",
            code="table_hidden",
            status_code=403,
        )

    safe_page = max(1, page)
    safe_size = max(1, min(page_size, 200))

    qs = scope_queryset(
        get_school_roster_members(school_id=member.school_id),
        member,
        owner_field="id",
        department_field="department_id",
        division_field="division_id",
    )
    if search and search.strip():
        q = search.strip()
        qs = qs.filter(
            Q(email__icontains=q)
            | Q(full_name__icontains=q)
            | Q(role__name__icontains=q)
            | Q(division__name__icontains=q)
            | Q(department__name__icontains=q)
        )

    total = qs.count()
    offset = (safe_page - 1) * safe_size
    raw_rows = [_serialize_member_row(item) for item in qs[offset : offset + safe_size]]
    policy = get_effective_table_policy(
        school_id=member.school_id,
        role_id=member.role_id,
        dataset_key=ROSTER_DATASET_KEY,
    )
    filtered_rows = apply_table_policy(
        raw_rows,
        school_id=member.school_id,
        role_id=member.role_id,
        dataset_key=ROSTER_DATASET_KEY,
    )
    school_flags = (
        member.school.feature_flags if isinstance(member.school.feature_flags, dict) else {}
    )
    masked_rows = mask_teacher_identity(
        filtered_rows,
        mask_teacher_names=member.role.mask_teacher_names,
        deidentified_mode=bool(school_flags.get("deidentified_mode", False)),
        name_fields=("full_name", "email", "supervisor_email"),
        id_field="id",
    )

    visible_core = [c for c in CORE_ROSTER_FIELDS if c not in policy.hidden_columns]
    visible_extra = [
        c for c in get_roster_extra_columns(member.school) if c not in policy.hidden_columns
    ]
    return {
        "total": total,
        "page": safe_page,
        "page_size": safe_size,
        "columns": visible_core,
        "extra_columns": visible_extra,
        "members": masked_rows,
    }


@router.post("/import/preview", response=RosterImportPreviewOut)
def preview_roster_upload(
    request: HttpRequest,
    file: Annotated[UploadedFile, File(...)],
    column_mapping: Annotated[str | None, Form(None)] = None,
):
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roster"):
        raise RuleViolation(
            "You do not have permission to import the staff roster.",
            code="forbidden",
            status_code=403,
        )
    parsed_mapping = _parse_column_mapping(column_mapping)
    return preview_roster_import(
        school=member.school,
        file_bytes=file.read(),
        filename=file.name or "",
        column_mapping=parsed_mapping,
    )


@router.post("/import/commit", response=RosterImportCommitOut)
def commit_roster_upload(
    request: HttpRequest,
    file: Annotated[UploadedFile, File(...)],
    column_mapping: Annotated[str | None, Form(None)] = None,
):
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roster"):
        raise RuleViolation(
            "You do not have permission to import the staff roster.",
            code="forbidden",
            status_code=403,
        )
    parsed_mapping = _parse_column_mapping(column_mapping)
    return commit_roster_import(
        school=member.school,
        file_bytes=file.read(),
        filename=file.name or "",
        column_mapping=parsed_mapping,
    )


def _serialize_single_member(item: SchoolMember) -> dict[str, Any]:
    return {
        "id": item.id,
        "email": item.email,
        "full_name": item.full_name,
        "role_id": item.role_id,
        "role": item.role.name,
        "division_id": item.division_id,
        "division": item.division.name if item.division else "",
        "department_id": item.department_id,
        "department": item.department.name if item.department else "",
        "supervisor_id": item.supervisor_id,
        "supervisor_email": item.supervisor.email if item.supervisor else "",
        "is_active": item.is_active,
    }


@router.get("/options", response=RosterOptionsOut)
def get_roster_options(request: HttpRequest):
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roster"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    school_id = member.school_id
    return {
        "roles": list(Role.objects.filter(school_id=school_id).values("id", "name")),
        "divisions": list(Division.objects.filter(school_id=school_id).values("id", "name")),
        "departments": list(Department.objects.filter(school_id=school_id).values("id", "name")),
        "supervisors": list(
            SchoolMember.objects.filter(school_id=school_id, is_active=True)
            .order_by("full_name", "email")
            .values("id", "full_name", "email")
        ),
    }


@router.post("/members", response=RosterMemberSingleOut)
def create_roster_member(request: HttpRequest, payload: RosterMemberCreateIn):
    enforce_csrf(request)
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roster"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    created = create_staff_member(
        school=member.school,
        email=payload.email,
        full_name=payload.full_name,
        role_id=payload.role_id,
        division_id=payload.division_id,
        department_id=payload.department_id,
        supervisor_id=payload.supervisor_id,
        is_active=payload.is_active,
    )
    return _serialize_single_member(created)


@router.patch("/members/{member_id}", response=RosterMemberSingleOut)
def patch_roster_member(request: HttpRequest, member_id: UUID, payload: RosterMemberUpdateIn):
    enforce_csrf(request)
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roster"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    updated = update_staff_member(
        actor=member,
        member_id=member_id,
        full_name=payload.full_name,
        role_id=payload.role_id,
        division_id=payload.division_id,
        department_id=payload.department_id,
        supervisor_id=payload.supervisor_id,
        is_active=payload.is_active,
        fields_set=set(payload.model_fields_set),
    )
    return _serialize_single_member(updated)


def _serialize_role(role: Role, member_count: int) -> dict[str, Any]:
    raw_perms = role.module_permissions if isinstance(role.module_permissions, dict) else {}
    perms = {k: bool(raw_perms.get(k, v)) for k, v in DEFAULT_MODULE_PERMISSIONS.items()}
    return {
        "id": role.id,
        "name": role.name,
        "slug": role.slug,
        "description": role.description,
        "data_scope": role.data_scope,
        "mask_teacher_names": role.mask_teacher_names,
        "is_system_default": role.is_system_default,
        "member_count": member_count,
        "module_permissions": perms,
    }


@roles_router.get("/roles", response=RolesListOut)
def list_school_roles(request: HttpRequest):
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roles"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    raw_flags = member.school.feature_flags if isinstance(member.school.feature_flags, dict) else {}
    school_flags = {k: bool(raw_flags.get(k, v)) for k, v in DEFAULT_FEATURE_FLAGS.items()}
    roles = (
        Role.objects.filter(school_id=member.school_id)
        .annotate(member_total=Count("members"))
        .order_by("sort_order", "name")
    )
    return {
        "school_feature_flags": school_flags,
        "roles": [_serialize_role(r, r.member_total) for r in roles],
    }


@roles_router.post("/roles", response=RoleItemOut)
def create_role_endpoint(request: HttpRequest, payload: RoleWriteIn):
    enforce_csrf(request)
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roles"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    role = create_school_role(
        school=member.school,
        name=payload.name,
        description=payload.description,
        data_scope=payload.data_scope,
        mask_teacher_names=payload.mask_teacher_names,
        module_permissions=payload.module_permissions,
    )
    return _serialize_role(role, 0)


@roles_router.patch("/roles/{role_id}", response=RoleItemOut)
def update_role_endpoint(request: HttpRequest, role_id: UUID, payload: RoleWriteIn):
    enforce_csrf(request)
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roles"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    role = update_school_role(
        school=member.school,
        role_id=role_id,
        name=payload.name,
        description=payload.description,
        data_scope=payload.data_scope,
        mask_teacher_names=payload.mask_teacher_names,
        module_permissions=payload.module_permissions,
    )
    return _serialize_role(role, role.members.count())


@roles_router.delete("/roles/{role_id}", response=OkOut)
def delete_role_endpoint(request: HttpRequest, role_id: UUID):
    enforce_csrf(request)
    member = _resolve_request_member(request)
    if not has_module_access(member, "manage_roles"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    delete_school_role(school=member.school, role_id=role_id)
    return {"ok": True}
