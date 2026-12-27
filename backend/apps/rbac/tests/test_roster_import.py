import io

import pytest
from django.core.exceptions import ValidationError
from openpyxl import Workbook

from apps.rbac.models import Role, SchoolMember
from apps.rbac.roster_import import commit_roster_import, preview_roster_import
from apps.rbac.services import seed_default_roles, upsert_school_member
from apps.schools.models import Department, Division, School
from common.errors import RuleViolation


def _make_xlsx_bytes(rows: list[list[object]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.mark.django_db
def test_school_member_supervisor_validation_blocks_cross_school_and_self():
    school_a = School.objects.create(name="School A", slug="school-a")
    school_b = School.objects.create(name="School B", slug="school-b")
    seed_default_roles(school_a)
    seed_default_roles(school_b)
    role_a = Role.objects.get(school=school_a, slug="teacher")
    role_b = Role.objects.get(school=school_b, slug="supervisor")

    member_a = upsert_school_member(school=school_a, email="t1@a.edu", role=role_a, full_name="T1")
    sup_b = upsert_school_member(school=school_b, email="sup@b.edu", role=role_b, full_name="SupB")

    member_a.supervisor = sup_b
    with pytest.raises(ValidationError) as exc:
        member_a.clean()
    assert "supervisor" in exc.value.message_dict

    member_a.supervisor = member_a
    with pytest.raises(ValidationError) as exc2:
        member_a.clean()
    assert "supervisor" in exc2.value.message_dict

    with pytest.raises(RuleViolation) as rv:
        upsert_school_member(school=school_a, email="t1@a.edu", role=role_a, supervisor=sup_b)
    assert rv.value.code == "cross_tenant_supervisor"


@pytest.mark.django_db
def test_preview_roster_import_fuzzy_headers_extra_columns_and_warnings():
    school = School.objects.create(name="Crystal Springs", slug="crystal-preview")
    seed_default_roles(school)

    csv_content = (
        b"Email Address,Teacher Name,School Role,School Division,Dept,Reports To,"
        b"Status,Employee ID,Campus Room\n"
        b"alice@csus.org,Alice Smith,,Upper School,Math,boss@csus.org,active,E-101,Room 12\n"
        b"boss@csus.org,Bob Boss,Supervisor,Upper School,Math,,true,E-100,Room 1\n"
        b"bad-email,No Email,Teacher,Upper School,Math,,true,E-102,Room 2\n"
        b"alice@csus.org,Alice Dup,Teacher,Upper School,Math,,true,E-103,Room 3\n"
        b"ghost@csus.org,Ghost,UnknownRole,Upper School,Math,missing@csus.org,maybe,E-104,Room 4\n"
    )

    preview = preview_roster_import(school=school, file_bytes=csv_content, filename="roster.csv")
    assert preview["column_mapping"] == {
        "email": "Email Address",
        "full_name": "Teacher Name",
        "role": "School Role",
        "division": "School Division",
        "department": "Dept",
        "supervisor_email": "Reports To",
        "is_active": "Status",
    }
    assert preview["extra_columns"] == ["Employee ID", "Campus Room"]
    assert preview["total_rows"] == 5
    assert preview["valid_rows"] == 2
    assert preview["skipped_rows"] == 3

    codes = {w["code"] for w in preview["warnings"]}
    assert {
        "default_role_teacher",
        "invalid_email",
        "duplicate_email",
        "unknown_role",
        "unknown_supervisor",
        "invalid_is_active",
    }.issubset(codes)


@pytest.mark.django_db
def test_commit_roster_import_csv_idempotent_two_pass_supervisor_and_extra_cols():
    school = School.objects.create(name="Oakridge", slug="oakridge-commit")
    seed_default_roles(school)

    # Teacher appears BEFORE supervisor in the CSV to verify pass-2 supervisor linking
    csv_content = (
        b"Email,Full Name,Role,Division,Department,Supervisor Email,Employee ID,Tenure Year\n"
        b"t1@oak.edu,Jane Teacher,,Upper School,Science,sup@oak.edu,EMP-1,2021\n"
        b"sup@oak.edu,Sam Supervisor,Supervisor,Upper School,Science,sup@oak.edu,EMP-2,2018\n"
    )

    first = commit_roster_import(school=school, file_bytes=csv_content, filename="staff.csv")
    assert first["created"] == 2
    assert first["updated"] == 0
    assert first["skipped"] == 0
    assert first["divisions_created"] == 1
    assert first["departments_created"] == 1
    assert first["supervisors_linked"] == 1
    assert first["extra_columns"] == ["Employee ID", "Tenure Year"]
    assert any(w["code"] == "self_supervisor" for w in first["warnings"])

    school.refresh_from_db()
    assert school.onboarding_status == School.OnboardingStatus.ROSTER_IMPORTED
    assert school.extra_config["roster_extra_columns"] == ["Employee ID", "Tenure Year"]

    teacher = SchoolMember.objects.get(school=school, email="t1@oak.edu")
    supervisor = SchoolMember.objects.get(school=school, email="sup@oak.edu")
    assert teacher.role.slug == "teacher"
    assert teacher.supervisor_id == supervisor.id
    assert supervisor.supervisor_id is None
    assert teacher.extra_attributes == {"Employee ID": "EMP-1", "Tenure Year": "2021"}

    # Idempotency: re-committing the exact same file updates in place with zero duplicates
    second = commit_roster_import(school=school, file_bytes=csv_content, filename="staff.csv")
    assert second["created"] == 0
    assert second["updated"] == 2
    assert second["divisions_created"] == 0
    assert second["departments_created"] == 0
    assert SchoolMember.objects.filter(school=school).count() == 2
    assert Division.objects.filter(school=school).count() == 1
    assert Department.objects.filter(school=school).count() == 1


@pytest.mark.django_db
def test_commit_roster_import_xlsx_and_cross_tenant_isolation():
    school_a = School.objects.create(name="Alpha", slug="alpha-xlsx")
    school_b = School.objects.create(name="Beta", slug="beta-xlsx")
    seed_default_roles(school_a)
    seed_default_roles(school_b)

    sup_b_role = Role.objects.get(school=school_b, slug="supervisor")
    upsert_school_member(
        school=school_b,
        email="sup@beta.edu",
        role=sup_b_role,
        full_name="Beta Sup",
    )

    xlsx_bytes = _make_xlsx_bytes(
        [
            ["Work Email", "Name", "Role", "Division", "Department", "Supervisor", "Badge"],
            ["ada@alpha.edu", "Ada", "Teacher", "Middle", "English", "sup@beta.edu", "B-42"],
        ]
    )
    res = commit_roster_import(school=school_a, file_bytes=xlsx_bytes, filename="roster.xlsx")
    assert res["created"] == 1
    assert res["supervisors_linked"] == 0
    assert any(w["code"] == "unknown_supervisor" for w in res["warnings"])

    ada = SchoolMember.objects.get(school=school_a, email="ada@alpha.edu")
    assert ada.supervisor is None
    assert ada.extra_attributes == {"Badge": "B-42"}
    assert SchoolMember.objects.filter(school=school_b).count() == 1
