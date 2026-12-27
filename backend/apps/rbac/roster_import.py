import csv
import io
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from openpyxl import load_workbook

from apps.rbac.models import Role, SchoolMember, normalize_email
from apps.rbac.selectors import ROSTER_EXTRA_COLUMNS_CONFIG_KEY, get_roster_extra_columns
from apps.schools.models import Department, Division, School
from common.errors import RuleViolation

CORE_ROSTER_FIELDS: tuple[str, ...] = (
    "email",
    "full_name",
    "role",
    "division",
    "department",
    "supervisor_email",
    "is_active",
)

CORE_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "email": (
        "email",
        "e mail",
        "email address",
        "staff email",
        "work email",
        "faculty email",
        "teacher email",
        "user email",
        "school email",
    ),
    "full_name": (
        "full name",
        "name",
        "staff name",
        "teacher name",
        "faculty name",
        "member name",
        "display name",
        "employee name",
    ),
    "role": (
        "role",
        "role name",
        "school role",
        "staff role",
        "position",
        "access role",
        "job role",
    ),
    "division": (
        "division",
        "school division",
        "div",
        "campus division",
        "grade division",
    ),
    "department": (
        "department",
        "dept",
        "academic department",
        "subject",
        "subject area",
        "team",
    ),
    "supervisor_email": (
        "supervisor email",
        "supervisor",
        "manager email",
        "manager",
        "reports to",
        "evaluator email",
        "evaluator",
        "lead email",
    ),
    "is_active": (
        "is active",
        "active",
        "status",
        "enabled",
        "employment status",
    ),
}

_TRUTHY_VALUES = frozenset({"true", "1", "yes", "y", "active", "enabled"})
_FALSY_VALUES = frozenset({"false", "0", "no", "n", "inactive", "disabled"})
_HEADER_NORMALIZER_RE = re.compile(r"[^a-z0-9]+")


def _normalize_header(header: str) -> str:
    return _HEADER_NORMALIZER_RE.sub(" ", header.strip().lower()).strip()


def _stringify_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip()


def _dedupe_headers(raw_headers: Sequence[Any]) -> list[str]:
    headers: list[str] = []
    seen: dict[str, int] = {}
    for idx, raw in enumerate(raw_headers, start=1):
        base = _stringify_cell(raw) or f"column_{idx}"
        count = seen.get(base, 0)
        seen[base] = count + 1
        headers.append(base if count == 0 else f"{base}_{count + 1}")
    return headers


def _parse_csv(file_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RuleViolation(
            "CSV file must be UTF-8 encoded.",
            code="invalid_csv_encoding",
        ) from exc
    reader = csv.reader(io.StringIO(text))
    raw_rows = list(reader)
    if not raw_rows or not any(_stringify_cell(cell) for cell in raw_rows[0]):
        raise RuleViolation("CSV file has no header row.", code="empty_roster_file")
    headers = _dedupe_headers(raw_rows[0])
    rows: list[dict[str, str]] = []
    for raw_row in raw_rows[1:]:
        values = [_stringify_cell(cell) for cell in raw_row]
        if not any(values):
            continue
        padded = values + [""] * max(0, len(headers) - len(values))
        rows.append(dict(zip(headers, padded[: len(headers)], strict=True)))
    return headers, rows


def _parse_xlsx(file_bytes: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        workbook = load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
    except Exception as exc:
        raise RuleViolation(
            "Invalid or corrupted XLSX workbook.",
            code="invalid_xlsx_file",
        ) from exc
    try:
        sheet = workbook.active
        if sheet is None:
            raise RuleViolation("XLSX workbook has no active sheet.", code="empty_roster_file")
        row_iter = sheet.iter_rows(values_only=True)
        try:
            header_row = next(row_iter)
        except StopIteration as exc:
            raise RuleViolation("XLSX file has no header row.", code="empty_roster_file") from exc
        if not any(_stringify_cell(cell) for cell in header_row):
            raise RuleViolation("XLSX file has no header row.", code="empty_roster_file")
        headers = _dedupe_headers(header_row)
        rows: list[dict[str, str]] = []
        for raw_row in row_iter:
            values = [_stringify_cell(cell) for cell in raw_row]
            if not any(values):
                continue
            padded = values + [""] * max(0, len(headers) - len(values))
            rows.append(dict(zip(headers, padded[: len(headers)], strict=True)))
        return headers, rows
    finally:
        workbook.close()


def parse_roster_file(file_bytes: bytes, filename: str) -> tuple[list[str], list[dict[str, str]]]:
    if not file_bytes:
        raise RuleViolation("Uploaded file is empty.", code="empty_roster_file")
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".csv":
        return _parse_csv(file_bytes)
    if suffix == ".xlsx":
        return _parse_xlsx(file_bytes)
    raise RuleViolation(
        "Unsupported file format. Please upload a .csv or .xlsx file.",
        code="unsupported_file_type",
    )


def auto_map_columns(
    headers: Sequence[str],
    override_mapping: Mapping[str, str | None] | None = None,
) -> tuple[dict[str, str | None], list[str]]:
    header_set = set(headers)
    normalized_lookup = {_normalize_header(h): h for h in headers}
    mapping: dict[str, str | None] = {field: None for field in CORE_ROSTER_FIELDS}
    used_headers: set[str] = set()

    if override_mapping:
        for field in CORE_ROSTER_FIELDS:
            if field not in override_mapping:
                continue
            target = override_mapping[field]
            if target is None or target == "":
                mapping[field] = None
                continue
            if target not in header_set:
                raise RuleViolation(
                    f"Mapped column '{target}' for '{field}' does not exist in uploaded file.",
                    code="invalid_column_mapping",
                )
            if target in used_headers:
                raise RuleViolation(
                    f"Column '{target}' cannot be mapped to multiple core fields.",
                    code="duplicate_column_mapping",
                )
            mapping[field] = target
            used_headers.add(target)

    for field in CORE_ROSTER_FIELDS:
        if override_mapping and field in override_mapping:
            continue
        for alias in CORE_FIELD_ALIASES[field]:
            matched = normalized_lookup.get(alias)
            if matched and matched not in used_headers:
                mapping[field] = matched
                used_headers.add(matched)
                break

    extra_columns = [h for h in headers if h not in used_headers]
    return mapping, extra_columns


def _is_valid_email(value: str) -> bool:
    try:
        validate_email(value)
    except ValidationError:
        return False
    return True


def _parse_is_active(raw: str) -> tuple[bool, bool]:
    cleaned = raw.strip().lower()
    if not cleaned:
        return True, True
    if cleaned in _TRUTHY_VALUES:
        return True, True
    if cleaned in _FALSY_VALUES:
        return False, True
    return True, False


def _build_role_lookup(school: School) -> tuple[dict[str, Role], Role | None]:
    roles = list(Role.objects.filter(school=school))
    lookup: dict[str, Role] = {}
    default_teacher: Role | None = None
    for role in roles:
        lookup[role.slug.strip().lower()] = role
        lookup[role.name.strip().lower()] = role
        if role.slug == "teacher":
            default_teacher = role
    return lookup, default_teacher


def _extract_row_values(
    raw_row: Mapping[str, str],
    mapping: Mapping[str, str | None],
    extra_columns: Sequence[str],
) -> tuple[dict[str, str], dict[str, str]]:
    core: dict[str, str] = {}
    for field in CORE_ROSTER_FIELDS:
        col = mapping.get(field)
        core[field] = raw_row.get(col, "").strip() if col else ""
    extra = {col: raw_row.get(col, "").strip() for col in extra_columns}
    return core, extra


def preview_roster_import(
    *,
    school: School,
    file_bytes: bytes,
    filename: str,
    column_mapping: Mapping[str, str | None] | None = None,
    preview_limit: int = 25,
) -> dict[str, Any]:
    headers, rows = parse_roster_file(file_bytes, filename)
    mapping, extra_columns = auto_map_columns(headers, override_mapping=column_mapping)
    role_lookup, default_teacher = _build_role_lookup(school)
    existing_emails = set(
        SchoolMember.objects.filter(school=school).values_list("email", flat=True)
    )

    file_emails: set[str] = set()
    for raw_row in rows:
        email_col = mapping.get("email")
        if email_col:
            norm = normalize_email(raw_row.get(email_col, ""))
            if norm and _is_valid_email(norm):
                file_emails.add(norm)
    known_emails = existing_emails | file_emails

    warnings: list[dict[str, Any]] = []
    sample_rows: list[dict[str, Any]] = []
    seen_emails: set[str] = set()
    valid_rows = 0

    if not mapping.get("email"):
        warnings.append(
            {
                "row_number": 0,
                "field": "email",
                "code": "missing_email_mapping",
                "message": "No column is mapped to 'email'. Map an email column before committing.",
            }
        )

    for idx, raw_row in enumerate(rows, start=2):
        core, extra = _extract_row_values(raw_row, mapping, extra_columns)
        email = normalize_email(core["email"])
        row_errors = False

        if not email or not _is_valid_email(email):
            row_errors = True
            warnings.append(
                {
                    "row_number": idx,
                    "field": "email",
                    "code": "invalid_email",
                    "message": f"Row {idx}: missing or invalid email '{core['email']}'.",
                }
            )
        elif email in seen_emails:
            row_errors = True
            warnings.append(
                {
                    "row_number": idx,
                    "field": "email",
                    "code": "duplicate_email",
                    "message": f"Row {idx}: duplicate email '{email}' in file (will be skipped).",
                }
            )
        else:
            seen_emails.add(email)

        role_raw = core["role"]
        resolved_role_name = ""
        if not role_raw:
            if default_teacher is None:
                row_errors = True
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "role",
                        "code": "missing_default_role",
                        "message": f"Row {idx}: blank role and school has no 'teacher' role.",
                    }
                )
            else:
                resolved_role_name = default_teacher.name
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "role",
                        "code": "default_role_teacher",
                        "message": (
                            f"Row {idx}: blank role will default to '{default_teacher.name}'."
                        ),
                    }
                )
        else:
            matched_role = role_lookup.get(role_raw.lower())
            if matched_role is None:
                row_errors = True
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "role",
                        "code": "unknown_role",
                        "message": (
                            f"Row {idx}: unknown role '{role_raw}' for this school "
                            "(row will be skipped)."
                        ),
                    }
                )
            else:
                resolved_role_name = matched_role.name

        sup_email = normalize_email(core["supervisor_email"])
        if sup_email:
            if sup_email == email:
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "supervisor_email",
                        "code": "self_supervisor",
                        "message": f"Row {idx}: member cannot supervise themselves (ignored).",
                    }
                )
            elif sup_email not in known_emails:
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "supervisor_email",
                        "code": "unknown_supervisor",
                        "message": (
                            f"Row {idx}: supervisor '{sup_email}' not found in school or file."
                        ),
                    }
                )

        is_active_val, active_ok = _parse_is_active(core["is_active"])
        if not active_ok:
            warnings.append(
                {
                    "row_number": idx,
                    "field": "is_active",
                    "code": "invalid_is_active",
                    "message": (
                        f"Row {idx}: unrecognized active value '{core['is_active']}', "
                        "defaulting to active."
                    ),
                }
            )

        if not row_errors:
            valid_rows += 1

        if len(sample_rows) < preview_limit:
            sample_rows.append(
                {
                    "row_number": idx,
                    "email": email,
                    "full_name": core["full_name"],
                    "role": resolved_role_name or role_raw,
                    "division": core["division"],
                    "department": core["department"],
                    "supervisor_email": sup_email,
                    "is_active": is_active_val,
                    "extra_attributes": extra,
                    "will_skip": row_errors,
                }
            )

    return {
        "filename": filename,
        "total_rows": len(rows),
        "valid_rows": valid_rows,
        "skipped_rows": len(rows) - valid_rows,
        "headers": headers,
        "column_mapping": mapping,
        "extra_columns": extra_columns,
        "existing_extra_columns": get_roster_extra_columns(school),
        "warnings": warnings,
        "sample_rows": sample_rows,
    }


def _get_or_create_named_entity(
    model_cls: type[Division] | type[Department],
    *,
    school: School,
    name: str,
    cache: dict[str, Any],
) -> tuple[Any, bool]:
    cleaned = name.strip()
    key = cleaned.lower()
    if key in cache:
        return cache[key], False
    existing = model_cls.objects.filter(school=school, name__iexact=cleaned).first()
    if existing is not None:
        cache[key] = existing
        return existing, False
    try:
        with transaction.atomic():
            obj, created = model_cls.objects.get_or_create(school=school, name=cleaned)
    except IntegrityError:
        obj = model_cls.objects.get(school=school, name__iexact=cleaned)
        created = False
    cache[key] = obj
    return obj, created


@transaction.atomic
def commit_roster_import(
    *,
    school: School,
    file_bytes: bytes,
    filename: str,
    column_mapping: Mapping[str, str | None] | None = None,
) -> dict[str, Any]:
    headers, rows = parse_roster_file(file_bytes, filename)
    mapping, extra_columns = auto_map_columns(headers, override_mapping=column_mapping)
    if not mapping.get("email"):
        raise RuleViolation(
            "An 'email' column mapping is required to commit a roster import.",
            code="missing_email_mapping",
        )

    locked_school = School.objects.select_for_update().get(pk=school.pk)
    role_lookup, default_teacher = _build_role_lookup(locked_school)
    division_cache: dict[str, Division] = {
        d.name.lower(): d for d in Division.objects.filter(school=locked_school)
    }
    department_cache: dict[str, Department] = {
        d.name.lower(): d for d in Department.objects.filter(school=locked_school)
    }

    warnings: list[dict[str, Any]] = []
    seen_emails: set[str] = set()
    imported_members: dict[str, SchoolMember] = {}
    pending_supervisors: list[tuple[int, SchoolMember, str]] = []

    created_count = 0
    updated_count = 0
    skipped_count = 0
    divisions_created = 0
    departments_created = 0
    supervisors_linked = 0

    for idx, raw_row in enumerate(rows, start=2):
        core, extra = _extract_row_values(raw_row, mapping, extra_columns)
        email = normalize_email(core["email"])
        if not email or not _is_valid_email(email):
            skipped_count += 1
            warnings.append(
                {
                    "row_number": idx,
                    "field": "email",
                    "code": "invalid_email",
                    "message": f"Row {idx}: skipped due to invalid email '{core['email']}'.",
                }
            )
            continue
        if email in seen_emails:
            skipped_count += 1
            warnings.append(
                {
                    "row_number": idx,
                    "field": "email",
                    "code": "duplicate_email",
                    "message": f"Row {idx}: skipped duplicate email '{email}'.",
                }
            )
            continue
        seen_emails.add(email)

        role_raw = core["role"]
        if not role_raw:
            role = default_teacher
            if role is None:
                skipped_count += 1
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "role",
                        "code": "missing_default_role",
                        "message": f"Row {idx}: skipped (no 'teacher' role configured).",
                    }
                )
                continue
        else:
            role = role_lookup.get(role_raw.lower())
            if role is None:
                skipped_count += 1
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "role",
                        "code": "unknown_role",
                        "message": f"Row {idx}: skipped unknown role '{role_raw}'.",
                    }
                )
                continue

        division: Division | None = None
        if core["division"]:
            division, div_created = _get_or_create_named_entity(
                Division,
                school=locked_school,
                name=core["division"],
                cache=division_cache,
            )
            if div_created:
                divisions_created += 1

        department: Department | None = None
        if core["department"]:
            department, dept_created = _get_or_create_named_entity(
                Department,
                school=locked_school,
                name=core["department"],
                cache=department_cache,
            )
            if dept_created:
                departments_created += 1

        is_active_val, active_ok = _parse_is_active(core["is_active"])
        if not active_ok:
            warnings.append(
                {
                    "row_number": idx,
                    "field": "is_active",
                    "code": "invalid_is_active",
                    "message": (
                        f"Row {idx}: unrecognized active value '{core['is_active']}', "
                        "defaulted to active."
                    ),
                }
            )

        existing = SchoolMember.objects.filter(school=locked_school, email=email).first()
        merged_extra = (
            dict(existing.extra_attributes)
            if existing and isinstance(existing.extra_attributes, dict)
            else {}
        )
        merged_extra.update(extra)

        defaults: dict[str, Any] = {
            "role": role,
            "full_name": core["full_name"],
            "division": division,
            "department": department,
            "is_active": is_active_val,
            "extra_attributes": merged_extra,
        }
        member, was_created = SchoolMember.objects.update_or_create(
            school=locked_school,
            email=email,
            defaults=defaults,
        )
        if was_created:
            created_count += 1
        else:
            updated_count += 1

        imported_members[email] = member
        sup_email = normalize_email(core["supervisor_email"])
        if sup_email:
            pending_supervisors.append((idx, member, sup_email))

    # Pass 2: link supervisors strictly within the same school
    if pending_supervisors:
        sup_emails = {sup_email for _, _, sup_email in pending_supervisors}
        existing_sups = {
            m.email: m
            for m in SchoolMember.objects.filter(school=locked_school, email__in=sup_emails)
        }
        existing_sups.update(imported_members)
        for idx, member, sup_email in pending_supervisors:
            if sup_email == member.email:
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "supervisor_email",
                        "code": "self_supervisor",
                        "message": f"Row {idx}: member cannot be their own supervisor.",
                    }
                )
                continue
            supervisor = existing_sups.get(sup_email)
            if supervisor is None:
                warnings.append(
                    {
                        "row_number": idx,
                        "field": "supervisor_email",
                        "code": "unknown_supervisor",
                        "message": f"Row {idx}: supervisor '{sup_email}' not found in school.",
                    }
                )
                continue
            if member.supervisor_id != supervisor.id:
                member.supervisor = supervisor
                member.save(update_fields=["supervisor", "updated_at"])
            supervisors_linked += 1

    merged_extra_cols = list(get_roster_extra_columns(locked_school))
    for col in extra_columns:
        if col not in merged_extra_cols:
            merged_extra_cols.append(col)

    updated_fields: list[str] = []
    config = (
        dict(locked_school.extra_config) if isinstance(locked_school.extra_config, dict) else {}
    )
    if extra_columns and config.get(ROSTER_EXTRA_COLUMNS_CONFIG_KEY) != merged_extra_cols:
        config[ROSTER_EXTRA_COLUMNS_CONFIG_KEY] = merged_extra_cols
        locked_school.extra_config = config
        updated_fields.append("extra_config")

    if (
        created_count > 0 or updated_count > 0
    ) and locked_school.onboarding_status == School.OnboardingStatus.SETUP:
        locked_school.onboarding_status = School.OnboardingStatus.ROSTER_IMPORTED
        updated_fields.append("onboarding_status")

    if updated_fields:
        updated_fields.append("updated_at")
        locked_school.save(update_fields=updated_fields)

    return {
        "created": created_count,
        "updated": updated_count,
        "skipped": skipped_count,
        "divisions_created": divisions_created,
        "departments_created": departments_created,
        "supervisors_linked": supervisors_linked,
        "extra_columns": merged_extra_cols,
        "warnings": warnings,
    }
