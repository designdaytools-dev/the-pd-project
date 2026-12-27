import json
from typing import Annotated, Any

from django.db.models import Q
from django.http import HttpRequest
from ninja import File, Form, Router
from ninja.files import UploadedFile
from ninja.security import django_auth

from apps.rbac.models import SchoolMember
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
    RosterImportCommitOut,
    RosterImportPreviewOut,
    RosterMembersOut,
)
from apps.rbac.selectors import (
    ROSTER_DATASET_KEY,
    get_active_member_for_user,
    get_effective_table_policy,
    get_roster_extra_columns,
    get_school_roster_members,
)
from apps.schools.models import School
from common.errors import RuleViolation

router = Router(tags=["roster"], auth=django_auth)


def _resolve_request_member(request: HttpRequest) -> SchoolMember:
    school: School | None = getattr(request, "school", None)
    if school is None:
        raise RuleViolation(
            "No active school is configured for this domain.",
            code="school_not_found",
            status_code=404,
        )
    user = request.user
    if not getattr(user, "is_authenticated", False):
        raise RuleViolation("Authentication required.", code="unauthenticated", status_code=401)
    member = get_active_member_for_user(school_id=school.id, user_id=user.id)
    if member is None:
        raise RuleViolation(
            "You do not have an active membership in this school.",
            code="forbidden",
            status_code=403,
        )
    return member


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
