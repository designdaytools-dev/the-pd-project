from uuid import UUID

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils.text import slugify

from apps.rbac.models import (
    DEFAULT_MODULE_PERMISSIONS,
    DataScope,
    Role,
    SchoolMember,
    normalize_email,
)
from apps.schools.models import DEFAULT_FEATURE_FLAGS, Department, Division, School
from common.errors import RuleViolation


def clamp_role_permissions_to_school(school: School, requested: dict[str, bool]) -> dict[str, bool]:
    school_flags = school.feature_flags if isinstance(school.feature_flags, dict) else {}
    clamped: dict[str, bool] = {}
    for key in DEFAULT_MODULE_PERMISSIONS:
        if key == "edit_raw_responses":
            # Strictly Super Admin only; never grantable via School Admin API.
            clamped[key] = False
            continue
        wanted = bool(requested.get(key, False))
        if wanted and key in DEFAULT_FEATURE_FLAGS:
            wanted = bool(school_flags.get(key, DEFAULT_FEATURE_FLAGS[key]))
        clamped[key] = wanted
    return clamped


def _resolve_school_fk(model_cls, school_id: UUID, obj_id: UUID | None, label: str):
    if obj_id is None:
        return None
    obj = model_cls.objects.filter(school_id=school_id, id=obj_id).first()
    if obj is None:
        raise RuleViolation(f"Selected {label} was not found in this school.", status_code=404)
    return obj


@transaction.atomic
def create_staff_member(
    *,
    school: School,
    email: str,
    full_name: str,
    role_id: UUID,
    division_id: UUID | None = None,
    department_id: UUID | None = None,
    supervisor_id: UUID | None = None,
    is_active: bool = True,
) -> SchoolMember:
    cleaned_email = normalize_email(email)
    try:
        validate_email(cleaned_email)
    except DjangoValidationError as exc:
        raise RuleViolation("Enter a valid email address.", code="invalid_email") from exc

    if SchoolMember.objects.filter(school=school, email__iexact=cleaned_email).exists():
        raise RuleViolation(
            "A staff member with this email already exists in your school.",
            code="duplicate_email",
            status_code=409,
        )

    role = _resolve_school_fk(Role, school.id, role_id, "role")
    division = _resolve_school_fk(Division, school.id, division_id, "division")
    department = _resolve_school_fk(Department, school.id, department_id, "department")
    supervisor = _resolve_school_fk(SchoolMember, school.id, supervisor_id, "supervisor")

    return SchoolMember.objects.create(
        school=school,
        email=cleaned_email,
        full_name=full_name.strip()[:255],
        role=role,
        division=division,
        department=department,
        supervisor=supervisor,
        is_active=is_active,
    )


@transaction.atomic
def update_staff_member(
    *,
    actor: SchoolMember,
    member_id: UUID,
    full_name: str | None = None,
    role_id: UUID | None = None,
    division_id: UUID | None = None,
    department_id: UUID | None = None,
    supervisor_id: UUID | None = None,
    is_active: bool | None = None,
    fields_set: set[str] | None = None,
) -> SchoolMember:
    target = (
        SchoolMember.objects.select_related("role", "division", "department", "supervisor")
        .filter(school_id=actor.school_id, id=member_id)
        .first()
    )
    if target is None:
        raise RuleViolation("Staff member not found.", code="not_found", status_code=404)

    provided = fields_set or set()
    if is_active is False and target.id == actor.id:
        raise RuleViolation(
            "You cannot deactivate your own account.",
            code="cannot_deactivate_self",
        )

    if "full_name" in provided and full_name is not None:
        target.full_name = full_name.strip()[:255]
    if "role_id" in provided and role_id is not None:
        target.role = _resolve_school_fk(Role, actor.school_id, role_id, "role")
    if "division_id" in provided:
        target.division = _resolve_school_fk(Division, actor.school_id, division_id, "division")
    if "department_id" in provided:
        target.department = _resolve_school_fk(
            Department, actor.school_id, department_id, "department"
        )
    if "supervisor_id" in provided:
        if supervisor_id == target.id:
            raise RuleViolation("A staff member cannot supervise themselves.")
        target.supervisor = _resolve_school_fk(
            SchoolMember, actor.school_id, supervisor_id, "supervisor"
        )
    if "is_active" in provided and is_active is not None:
        target.is_active = is_active

    target.save()
    return target


def _validate_data_scope(scope: str) -> str:
    valid = {choice.value for choice in DataScope}
    if scope not in valid:
        raise RuleViolation("Invalid data scope.", code="invalid_data_scope")
    return scope


@transaction.atomic
def create_school_role(
    *,
    school: School,
    name: str,
    description: str,
    data_scope: str,
    mask_teacher_names: bool,
    module_permissions: dict[str, bool],
) -> Role:
    cleaned_name = name.strip()
    if not cleaned_name:
        raise RuleViolation("Role name is required.", code="invalid_name")
    slug = slugify(cleaned_name)[:120]
    if not slug:
        raise RuleViolation("Role name must contain letters or numbers.", code="invalid_name")

    scope = _validate_data_scope(data_scope)
    clamped = clamp_role_permissions_to_school(school, module_permissions)
    try:
        return Role.objects.create(
            school=school,
            name=cleaned_name[:120],
            slug=slug,
            description=description.strip()[:255],
            data_scope=scope,
            mask_teacher_names=mask_teacher_names,
            module_permissions=clamped,
            is_system_default=False,
        )
    except IntegrityError as exc:
        raise RuleViolation(
            "A role with this name already exists in your school.",
            code="duplicate_role",
            status_code=409,
        ) from exc


@transaction.atomic
def update_school_role(
    *,
    school: School,
    role_id: UUID,
    name: str,
    description: str,
    data_scope: str,
    mask_teacher_names: bool,
    module_permissions: dict[str, bool],
) -> Role:
    role = Role.objects.filter(school=school, id=role_id).first()
    if role is None:
        raise RuleViolation("Role not found.", code="not_found", status_code=404)

    cleaned_name = name.strip()
    if not cleaned_name:
        raise RuleViolation("Role name is required.", code="invalid_name")

    role.name = cleaned_name[:120]
    role.description = description.strip()[:255]
    role.data_scope = _validate_data_scope(data_scope)
    role.mask_teacher_names = mask_teacher_names
    role.module_permissions = clamp_role_permissions_to_school(school, module_permissions)
    role.save()
    return role


@transaction.atomic
def delete_school_role(*, school: School, role_id: UUID) -> None:
    role = Role.objects.filter(school=school, id=role_id).first()
    if role is None:
        raise RuleViolation("Role not found.", code="not_found", status_code=404)
    if role.is_system_default:
        raise RuleViolation(
            "System default roles cannot be deleted.",
            code="system_role_protected",
        )
    if role.members.exists():
        raise RuleViolation(
            "Reassign staff members before deleting this role.",
            code="role_in_use",
            status_code=409,
        )
    role.delete()
