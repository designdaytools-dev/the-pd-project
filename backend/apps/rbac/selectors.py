from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db.models import QuerySet

from apps.rbac.models import (
    ALL_TABLES_KEY,
    Role,
    RoleColumnPolicy,
    SchoolMember,
    normalize_dataset_key,
    normalize_email,
)
from apps.schools.models import School

ROSTER_DATASET_KEY = "roster"
ROSTER_EXTRA_COLUMNS_CONFIG_KEY = "roster_extra_columns"


@dataclass(frozen=True)
class EffectiveTablePolicy:
    hide_table: bool
    hidden_columns: frozenset[str]
    hidden_row_rules: tuple[dict[str, Any], ...]


def get_school_roles(*, school_id: UUID) -> list[Role]:
    return list(Role.objects.filter(school_id=school_id).order_by("sort_order", "name"))


def get_active_member_by_email(*, school_id: UUID, email: str) -> SchoolMember | None:
    normalized = normalize_email(email)
    if not normalized:
        return None
    return (
        SchoolMember.objects.select_related(
            "school", "role", "division", "department", "supervisor", "user"
        )
        .filter(school_id=school_id, email=normalized, is_active=True, school__is_active=True)
        .first()
    )


def get_active_member_for_user(*, school_id: UUID, user_id: int) -> SchoolMember | None:
    return (
        SchoolMember.objects.select_related(
            "school", "role", "division", "department", "supervisor", "user"
        )
        .filter(school_id=school_id, user_id=user_id, is_active=True, school__is_active=True)
        .first()
    )


def get_school_roster_members(*, school_id: UUID) -> QuerySet[SchoolMember]:
    return (
        SchoolMember.objects.select_related(
            "school", "role", "division", "department", "supervisor"
        )
        .filter(school_id=school_id)
        .order_by("full_name", "email")
    )


def get_roster_extra_columns(school: School) -> list[str]:
    config = school.extra_config if isinstance(school.extra_config, dict) else {}
    raw = config.get(ROSTER_EXTRA_COLUMNS_CONFIG_KEY, [])
    if not isinstance(raw, list):
        return []
    seen: set[str] = set()
    columns: list[str] = []
    for item in raw:
        if isinstance(item, str) and item.strip() and item not in seen:
            seen.add(item)
            columns.append(item)
    return columns


def get_effective_table_policy(
    *,
    school_id: UUID,
    role_id: UUID,
    dataset_key: str,
) -> EffectiveTablePolicy:
    normalized_key = normalize_dataset_key(dataset_key)
    keys = (
        [ALL_TABLES_KEY] if normalized_key == ALL_TABLES_KEY else [ALL_TABLES_KEY, normalized_key]
    )
    policies = list(
        RoleColumnPolicy.objects.filter(
            school_id=school_id,
            role_id=role_id,
            dataset_key__in=keys,
        )
    )
    hide_table = any(policy.hide_table for policy in policies)
    hidden_columns: set[str] = set()
    hidden_row_rules: list[dict[str, Any]] = []
    for policy in policies:
        if isinstance(policy.hidden_columns, list):
            hidden_columns.update(col for col in policy.hidden_columns if isinstance(col, str))
        if isinstance(policy.hidden_row_rules, list):
            hidden_row_rules.extend(
                rule for rule in policy.hidden_row_rules if isinstance(rule, dict)
            )
    return EffectiveTablePolicy(
        hide_table=hide_table,
        hidden_columns=frozenset(hidden_columns),
        hidden_row_rules=tuple(hidden_row_rules),
    )
