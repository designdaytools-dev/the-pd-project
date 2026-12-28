from dataclasses import dataclass
from typing import Any

from django.contrib.auth.models import AbstractBaseUser
from django.db import transaction

from apps.rbac.models import (
    ALL_TABLES_KEY,
    ALLOWED_ROW_RULE_OPS,
    DEFAULT_MODULE_PERMISSIONS,
    DataScope,
    Role,
    RoleColumnPolicy,
    SchoolMember,
    normalize_dataset_key,
    normalize_email,
)
from apps.schools.models import Department, Division, School
from common.errors import RuleViolation


@dataclass(frozen=True)
class DefaultRoleSpec:
    name: str
    slug: str
    description: str
    data_scope: str
    sort_order: int
    permissions: dict[str, bool]


def _perms(**overrides: bool) -> dict[str, bool]:
    merged = dict(DEFAULT_MODULE_PERMISSIONS)
    merged.update(overrides)
    return merged


DEFAULT_ROLE_SPECS: tuple[DefaultRoleSpec, ...] = (
    DefaultRoleSpec(
        name="School Admin",
        slug="school-admin",
        description="Full school-wide leadership, setup, roster, and role administration.",
        data_scope=DataScope.SCHOOL,
        sort_order=10,
        permissions=_perms(
            insights=True,
            takeaways=True,
            support_feedback=True,
            goals=True,
            pd_log=True,
            observations=True,
            peer_feedback=True,
            raw_responses=True,
            edit_raw_responses=False,
            export_csv=True,
            admin_setup=True,
            manage_roles=True,
            manage_roster=True,
            manage_access_codes=True,
            import_surveys=True,
        ),
    ),
    DefaultRoleSpec(
        name="Division Head",
        slug="division-head",
        description="Oversees all departments and faculty within an assigned division.",
        data_scope=DataScope.DIVISION,
        sort_order=20,
        permissions=_perms(
            insights=True,
            takeaways=True,
            support_feedback=True,
            goals=True,
            pd_log=True,
            observations=True,
            peer_feedback=True,
            raw_responses=True,
            export_csv=True,
        ),
    ),
    DefaultRoleSpec(
        name="Supervisor",
        slug="supervisor",
        description="Evaluates and coaches assigned faculty across their department.",
        data_scope=DataScope.DEPARTMENT,
        sort_order=30,
        permissions=_perms(
            insights=True,
            takeaways=True,
            support_feedback=True,
            goals=True,
            pd_log=True,
            observations=True,
            peer_feedback=True,
            raw_responses=True,
            export_csv=True,
        ),
    ),
    DefaultRoleSpec(
        name="Department Chair",
        slug="department-chair",
        description="Leads department analytics, heatmaps, and teacher development.",
        data_scope=DataScope.DEPARTMENT,
        sort_order=40,
        permissions=_perms(
            insights=True,
            takeaways=True,
            support_feedback=True,
            goals=True,
            pd_log=True,
            observations=True,
            peer_feedback=True,
            raw_responses=True,
            export_csv=True,
        ),
    ),
    DefaultRoleSpec(
        name="Teacher",
        slug="teacher",
        description="Views own classes, survey insights, takeaways, goals, and PD log.",
        data_scope=DataScope.OWN,
        sort_order=50,
        permissions=_perms(
            insights=True,
            takeaways=True,
            support_feedback=True,
            goals=True,
            pd_log=True,
            observations=False,
            peer_feedback=True,
            raw_responses=True,
            export_csv=False,
        ),
    ),
)

DEFAULT_HIDDEN_COLUMNS: list[str] = ["student_external_id"]


@transaction.atomic
def seed_default_roles(school: School) -> list[Role]:
    """Idempotently seed starter roles and default privacy policies for a school."""
    seeded: list[Role] = []
    for spec in DEFAULT_ROLE_SPECS:
        role, _ = Role.objects.get_or_create(
            school=school,
            slug=spec.slug,
            defaults={
                "name": spec.name,
                "description": spec.description,
                "data_scope": spec.data_scope,
                "module_permissions": dict(spec.permissions),
                "mask_teacher_names": False,
                "is_system_default": True,
                "sort_order": spec.sort_order,
            },
        )
        RoleColumnPolicy.objects.get_or_create(
            role=role,
            dataset_key=ALL_TABLES_KEY,
            defaults={
                "school": school,
                "hide_table": False,
                "hidden_columns": list(DEFAULT_HIDDEN_COLUMNS),
                "hidden_row_rules": [],
            },
        )
        seeded.append(role)
    return seeded


def validate_member_tenant_links(
    *,
    school: School,
    role: Role,
    division: Division | None = None,
    department: Department | None = None,
    supervisor: SchoolMember | None = None,
    member_id: Any = None,
) -> None:
    if role.school_id != school.id:
        raise RuleViolation("Role must belong to the same school.", code="cross_tenant_role")
    if division is not None and division.school_id != school.id:
        raise RuleViolation(
            "Division must belong to the same school.",
            code="cross_tenant_division",
        )
    if department is not None and department.school_id != school.id:
        raise RuleViolation(
            "Department must belong to the same school.",
            code="cross_tenant_department",
        )
    if supervisor is not None:
        if supervisor.school_id != school.id:
            raise RuleViolation(
                "Supervisor must belong to the same school.",
                code="cross_tenant_supervisor",
            )
        if member_id is not None and supervisor.id == member_id:
            raise RuleViolation(
                "A member cannot be their own supervisor.",
                code="self_supervisor",
            )


@transaction.atomic
def upsert_school_member(
    *,
    school: School,
    email: str,
    role: Role,
    full_name: str = "",
    division: Division | None = None,
    department: Department | None = None,
    supervisor: SchoolMember | None = None,
    extra_attributes: dict[str, Any] | None = None,
    user: AbstractBaseUser | None = None,
    is_active: bool = True,
) -> SchoolMember:
    normalized = normalize_email(email)
    if not normalized:
        raise RuleViolation("Email is required.", code="invalid_email")
    existing = SchoolMember.objects.filter(school=school, email=normalized).first()
    validate_member_tenant_links(
        school=school,
        role=role,
        division=division,
        department=department,
        supervisor=supervisor,
        member_id=existing.id if existing else None,
    )
    defaults: dict[str, Any] = {
        "role": role,
        "full_name": full_name.strip(),
        "division": division,
        "department": department,
        "supervisor": supervisor,
        "user": user,
        "is_active": is_active,
    }
    if extra_attributes is not None:
        defaults["extra_attributes"] = dict(extra_attributes)
    member, _ = SchoolMember.objects.update_or_create(
        school=school,
        email=normalized,
        defaults=defaults,
    )
    return member


@transaction.atomic
def upsert_table_policy(
    *,
    school: School,
    role: Role,
    dataset_key: str = ALL_TABLES_KEY,
    hide_table: bool = False,
    hidden_columns: list[str] | None = None,
    hidden_row_rules: list[dict[str, Any]] | None = None,
) -> RoleColumnPolicy:
    if role.school_id != school.id:
        raise RuleViolation("Role must belong to the same school.", code="cross_tenant_role")
    columns = [c.strip() for c in (hidden_columns or []) if isinstance(c, str) and c.strip()]
    rules = hidden_row_rules or []
    for rule in rules:
        if (
            not isinstance(rule, dict)
            or not isinstance(rule.get("field"), str)
            or not rule["field"].strip()
            or rule.get("op") not in ALLOWED_ROW_RULE_OPS
            or "value" not in rule
        ):
            raise RuleViolation(
                "Invalid row rule: requires 'field', 'op' in (eq, neq, in, not_in), and 'value'.",
                code="invalid_row_rule",
            )
    policy, _ = RoleColumnPolicy.objects.update_or_create(
        role=role,
        dataset_key=normalize_dataset_key(dataset_key),
        defaults={
            "school": school,
            "hide_table": hide_table,
            "hidden_columns": columns,
            "hidden_row_rules": rules,
        },
    )
    return policy
