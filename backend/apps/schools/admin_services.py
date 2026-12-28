from datetime import date
from uuid import UUID
from zoneinfo import available_timezones

from django.db import IntegrityError, transaction

from apps.schools.models import AcademicTerm, Department, Division, School
from apps.schools.services import invalidate_school_domains_cache
from common.errors import RuleViolation

VALID_TIMEZONES = frozenset(available_timezones())


@transaction.atomic
def update_school_settings(
    *,
    school: School,
    timezone: str | None = None,
    allow_access_code_login: bool | None = None,
    allowed_email_domains: list[str] | None = None,
) -> School:
    update_fields: list[str] = []
    if timezone is not None:
        tz = timezone.strip()
        if tz not in VALID_TIMEZONES:
            raise RuleViolation("Invalid timezone identifier.", code="invalid_timezone")
        school.timezone = tz
        update_fields.append("timezone")
    if allow_access_code_login is not None:
        school.allow_access_code_login = bool(allow_access_code_login)
        update_fields.append("allow_access_code_login")
    if allowed_email_domains is not None:
        parsed: list[str] = []
        for domain in allowed_email_domains:
            cleaned = domain.strip().lower().lstrip("@")
            if cleaned and cleaned not in parsed:
                parsed.append(cleaned)
        school.allowed_email_domains = parsed
        update_fields.append("allowed_email_domains")

    if update_fields:
        school.save(update_fields=update_fields)
        invalidate_school_domains_cache(school)
    return school


def create_division(*, school: School, name: str) -> Division:
    cleaned = name.strip()
    if not cleaned:
        raise RuleViolation("Division name is required.", code="invalid_name")
    try:
        return Division.objects.create(school=school, name=cleaned[:120])
    except IntegrityError as exc:
        raise RuleViolation(
            "A division with this name already exists.",
            code="duplicate_division",
            status_code=409,
        ) from exc


def delete_division(*, school: School, division_id: UUID) -> None:
    division = Division.objects.filter(school=school, id=division_id).first()
    if division is None:
        raise RuleViolation("Division not found.", code="not_found", status_code=404)
    division.delete()


def create_department(*, school: School, name: str) -> Department:
    cleaned = name.strip()
    if not cleaned:
        raise RuleViolation("Department name is required.", code="invalid_name")
    try:
        return Department.objects.create(school=school, name=cleaned[:120])
    except IntegrityError as exc:
        raise RuleViolation(
            "A department with this name already exists.",
            code="duplicate_department",
            status_code=409,
        ) from exc


def delete_department(*, school: School, department_id: UUID) -> None:
    department = Department.objects.filter(school=school, id=department_id).first()
    if department is None:
        raise RuleViolation("Department not found.", code="not_found", status_code=404)
    department.delete()


@transaction.atomic
def create_academic_term(
    *,
    school: School,
    name: str,
    start_date: date | None = None,
    end_date: date | None = None,
    is_current: bool = False,
) -> AcademicTerm:
    cleaned = name.strip()
    if not cleaned:
        raise RuleViolation("Term name is required.", code="invalid_name")
    if start_date and end_date and end_date < start_date:
        raise RuleViolation("End date must be on or after start date.", code="invalid_dates")
    if is_current:
        AcademicTerm.objects.filter(school=school, is_current=True).update(is_current=False)
    try:
        return AcademicTerm.objects.create(
            school=school,
            name=cleaned[:120],
            start_date=start_date,
            end_date=end_date,
            is_current=is_current,
        )
    except IntegrityError as exc:
        raise RuleViolation(
            "An academic term with this name already exists.",
            code="duplicate_term",
            status_code=409,
        ) from exc


@transaction.atomic
def update_academic_term(
    *,
    school: School,
    term_id: UUID,
    name: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    is_current: bool | None = None,
    fields_set: set[str] | None = None,
) -> AcademicTerm:
    term = AcademicTerm.objects.filter(school=school, id=term_id).first()
    if term is None:
        raise RuleViolation("Academic term not found.", code="not_found", status_code=404)

    provided = fields_set or set()
    if "name" in provided and name is not None:
        cleaned = name.strip()
        if not cleaned:
            raise RuleViolation("Term name is required.", code="invalid_name")
        term.name = cleaned[:120]
    if "start_date" in provided:
        term.start_date = start_date
    if "end_date" in provided:
        term.end_date = end_date
    if term.start_date and term.end_date and term.end_date < term.start_date:
        raise RuleViolation("End date must be on or after start date.", code="invalid_dates")
    if "is_current" in provided and is_current is not None:
        if is_current:
            AcademicTerm.objects.filter(school=school, is_current=True).exclude(id=term.id).update(
                is_current=False
            )
        term.is_current = is_current

    term.save()
    return term


def delete_academic_term(*, school: School, term_id: UUID) -> None:
    term = AcademicTerm.objects.filter(school=school, id=term_id).first()
    if term is None:
        raise RuleViolation("Academic term not found.", code="not_found", status_code=404)
    term.delete()
