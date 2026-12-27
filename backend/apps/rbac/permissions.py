from collections.abc import Iterable, Mapping, Sequence
from typing import Any
from uuid import UUID

from django.db.models import QuerySet

from apps.rbac.models import DataScope, SchoolMember
from apps.rbac.selectors import get_effective_table_policy
from apps.schools.models import DEFAULT_FEATURE_FLAGS


def has_module_access(member: SchoolMember | None, module_key: str) -> bool:
    """Layer 1: Verify member & school are active, role allows module, and school flag is on."""
    if member is None or not member.is_active or not member.school.is_active:
        return False
    role_perms = member.role.module_permissions or {}
    if not bool(role_perms.get(module_key, False)):
        return False
    if module_key in DEFAULT_FEATURE_FLAGS:
        school_flags = member.school.feature_flags or {}
        if not bool(school_flags.get(module_key, DEFAULT_FEATURE_FLAGS[module_key])):
            return False
    return True


def can_view_table(member: SchoolMember | None, dataset_key: str) -> bool:
    """Layer 2a: Check whether a table/dataset is hidden for this member's role."""
    if member is None or not member.is_active or not member.school.is_active:
        return False
    policy = get_effective_table_policy(
        school_id=member.school_id,
        role_id=member.role_id,
        dataset_key=dataset_key,
    )
    return not policy.hide_table


def can_access_target(
    member: SchoolMember | None,
    *,
    target_school_id: UUID,
    target_member_id: UUID | None = None,
    target_department_id: UUID | None = None,
    target_division_id: UUID | None = None,
) -> bool:
    """Layer 2b: Strict tenant isolation + row-level data_scope check."""
    if member is None or not member.is_active or not member.school.is_active:
        return False
    if member.school_id != target_school_id:
        return False
    scope = member.role.data_scope
    if scope == DataScope.SCHOOL:
        return True
    if scope == DataScope.DIVISION:
        if member.division_id is not None and target_division_id == member.division_id:
            return True
        return target_member_id is not None and target_member_id == member.id
    if scope == DataScope.DEPARTMENT:
        if member.department_id is not None and target_department_id == member.department_id:
            return True
        return target_member_id is not None and target_member_id == member.id
    if scope == DataScope.OWN:
        return target_member_id is not None and target_member_id == member.id
    return False


def scope_queryset(
    qs: QuerySet[Any],
    member: SchoolMember | None,
    *,
    school_field: str = "school_id",
    owner_field: str | None = "member_id",
    department_field: str | None = "department_id",
    division_field: str | None = "division_id",
) -> QuerySet[Any]:
    """Layer 2c: Filter a queryset by school_id and the member's data_scope."""
    if member is None or not member.is_active or not member.school.is_active:
        return qs.none()
    scoped = qs.filter(**{school_field: member.school_id})
    scope = member.role.data_scope
    if scope == DataScope.SCHOOL:
        return scoped
    if scope == DataScope.DIVISION:
        if division_field and member.division_id is not None:
            return scoped.filter(**{division_field: member.division_id})
        if owner_field:
            return scoped.filter(**{owner_field: member.id})
        return qs.none()
    if scope == DataScope.DEPARTMENT:
        if department_field and member.department_id is not None:
            return scoped.filter(**{department_field: member.department_id})
        if owner_field:
            return scoped.filter(**{owner_field: member.id})
        return qs.none()
    if scope == DataScope.OWN:
        if owner_field:
            return scoped.filter(**{owner_field: member.id})
        return qs.none()
    return qs.none()


def _matches_row_rule(row: Mapping[str, Any], rule: Mapping[str, Any]) -> bool:
    field = rule.get("field")
    op = rule.get("op")
    expected = rule.get("value")
    if not isinstance(field, str):
        return False
    if field in row:
        actual = row[field]
    else:
        extra = row.get("extra_attributes")
        if isinstance(extra, Mapping) and field in extra:
            actual = extra[field]
        else:
            return False
    if op == "eq":
        return bool(actual == expected)
    if op == "neq":
        return bool(actual != expected)
    if op == "in":
        return isinstance(expected, (list, tuple, set, frozenset)) and actual in expected
    if op == "not_in":
        return isinstance(expected, (list, tuple, set, frozenset)) and actual not in expected
    return False


def apply_table_policy(
    rows: Iterable[Mapping[str, Any]],
    *,
    school_id: UUID,
    role_id: UUID,
    dataset_key: str,
) -> list[dict[str, Any]]:
    """Layer 3a: Enforce hide_table, hidden_row_rules, and hidden_columns server-side."""
    policy = get_effective_table_policy(
        school_id=school_id,
        role_id=role_id,
        dataset_key=dataset_key,
    )
    if policy.hide_table:
        return []
    result: list[dict[str, Any]] = []
    for row in rows:
        if any(_matches_row_rule(row, rule) for rule in policy.hidden_row_rules):
            continue
        cleaned: dict[str, Any] = {}
        for k, v in row.items():
            if k in policy.hidden_columns:
                continue
            if k == "extra_attributes" and isinstance(v, Mapping):
                cleaned[k] = {ek: ev for ek, ev in v.items() if ek not in policy.hidden_columns}
            else:
                cleaned[k] = v
        result.append(cleaned)
    return result


def strip_hidden_columns(
    rows: Iterable[Mapping[str, Any]],
    *,
    school_id: UUID,
    role_id: UUID,
    dataset_key: str,
) -> list[dict[str, Any]]:
    """Strip hidden columns (and enforce table/row policies) for a role and dataset."""
    return apply_table_policy(
        rows,
        school_id=school_id,
        role_id=role_id,
        dataset_key=dataset_key,
    )


def mask_teacher_identity(
    rows: Iterable[Mapping[str, Any]],
    *,
    mask_teacher_names: bool,
    deidentified_mode: bool = False,
    name_fields: Sequence[str] = ("teacher_name", "teacher_email"),
    id_field: str = "teacher_id",
) -> list[dict[str, Any]]:
    """Layer 3b: Deterministically mask teacher names/emails when role or school requires it."""
    if not (mask_teacher_names or deidentified_mode):
        return [dict(row) for row in rows]
    aliases: dict[str, str] = {}
    masked_rows: list[dict[str, Any]] = []
    for row in rows:
        updated = dict(row)
        identity_key = str(
            row.get(id_field) or next((row[f] for f in name_fields if row.get(f)), "")
        )
        if identity_key:
            if identity_key not in aliases:
                aliases[identity_key] = f"Teacher #{len(aliases) + 1}"
            label = aliases[identity_key]
        else:
            label = "Teacher"
        for field in name_fields:
            if field in updated and updated[field] not in (None, ""):
                updated[field] = label
        masked_rows.append(updated)
    return masked_rows
