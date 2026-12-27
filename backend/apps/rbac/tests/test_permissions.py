import pytest

from apps.rbac.models import DataScope, Role, SchoolMember
from apps.rbac.permissions import (
    apply_table_policy,
    can_access_target,
    can_view_table,
    has_module_access,
    mask_teacher_identity,
    scope_queryset,
    strip_hidden_columns,
)
from apps.rbac.services import seed_default_roles, upsert_school_member, upsert_table_policy
from apps.schools.models import Department, Division, School


@pytest.mark.django_db
def test_cross_tenant_isolation_and_data_scope_enforcement() -> None:
    school_a = School.objects.create(name="School A", slug="school-a")
    school_b = School.objects.create(name="School B", slug="school-b")
    roles_a = {r.slug: r for r in seed_default_roles(school_a)}
    roles_b = {r.slug: r for r in seed_default_roles(school_b)}

    upper_a = Division.objects.create(school=school_a, name="Upper")
    middle_a = Division.objects.create(school=school_a, name="Middle")
    math_a = Department.objects.create(school=school_a, name="Math")
    sci_a = Department.objects.create(school=school_a, name="Science")

    admin_a = upsert_school_member(
        school=school_a, email="admin@a.edu", role=roles_a["school-admin"]
    )
    div_head_a = upsert_school_member(
        school=school_a,
        email="head@a.edu",
        role=roles_a["division-head"],
        division=upper_a,
    )
    supervisor_a = upsert_school_member(
        school=school_a,
        email="sup@a.edu",
        role=roles_a["supervisor"],
        division=upper_a,
        department=math_a,
    )
    teacher_1 = upsert_school_member(
        school=school_a,
        email="t1@a.edu",
        role=roles_a["teacher"],
        division=upper_a,
        department=math_a,
    )
    teacher_2 = upsert_school_member(
        school=school_a,
        email="t2@a.edu",
        role=roles_a["teacher"],
        division=middle_a,
        department=sci_a,
    )
    teacher_b = upsert_school_member(school=school_b, email="tb@b.edu", role=roles_b["teacher"])

    # Cross-school access is ALWAYS denied, even for School Admin.
    assert not can_access_target(
        admin_a,
        target_school_id=school_b.id,
        target_member_id=teacher_b.id,
    )

    # OWN scope: Teacher 1 can see self, NOT Teacher 2.
    assert can_access_target(teacher_1, target_school_id=school_a.id, target_member_id=teacher_1.id)
    assert not can_access_target(
        teacher_1,
        target_school_id=school_a.id,
        target_member_id=teacher_2.id,
        target_department_id=sci_a.id,
        target_division_id=middle_a.id,
    )

    # DEPARTMENT scope: Supervisor sees Math teacher, NOT Science teacher.
    assert can_access_target(
        supervisor_a,
        target_school_id=school_a.id,
        target_member_id=teacher_1.id,
        target_department_id=math_a.id,
    )
    assert not can_access_target(
        supervisor_a,
        target_school_id=school_a.id,
        target_member_id=teacher_2.id,
        target_department_id=sci_a.id,
    )

    # DIVISION scope: Division Head sees Upper, NOT Middle.
    assert can_access_target(
        div_head_a,
        target_school_id=school_a.id,
        target_division_id=upper_a.id,
    )
    assert not can_access_target(
        div_head_a,
        target_school_id=school_a.id,
        target_division_id=middle_a.id,
    )

    # Queryset scoping enforces tenant + scope.
    all_members = SchoolMember.objects.all()
    assert set(scope_queryset(all_members, teacher_1, owner_field="id")) == {teacher_1}
    assert set(scope_queryset(all_members, supervisor_a, owner_field="id")) == {
        supervisor_a,
        teacher_1,
    }
    assert set(scope_queryset(all_members, div_head_a, owner_field="id")) == {
        div_head_a,
        supervisor_a,
        teacher_1,
    }
    assert teacher_b not in set(scope_queryset(all_members, admin_a, owner_field="id"))


@pytest.mark.django_db
def test_module_access_respects_role_and_school_feature_flags() -> None:
    school = School.objects.create(
        name="Crystal Springs",
        slug="crystal-springs",
        feature_flags={"insights": True, "goals": False},
    )
    roles = {r.slug: r for r in seed_default_roles(school)}
    teacher = upsert_school_member(school=school, email="t@cs.edu", role=roles["teacher"])

    assert has_module_access(teacher, "insights") is True
    # Role permits goals, but school feature_flag is False -> blocked.
    assert has_module_access(teacher, "goals") is False
    # Teacher does not have manage_roles permission -> blocked.
    assert has_module_access(teacher, "manage_roles") is False

    # Deactivating member blocks everything immediately.
    teacher.is_active = False
    teacher.save(update_fields=["is_active"])
    assert has_module_access(teacher, "insights") is False


@pytest.mark.django_db
def test_table_column_and_row_hiding_plus_teacher_masking() -> None:
    school = School.objects.create(name="Oakridge", slug="oakridge")
    custom_role = Role.objects.create(
        school=school,
        name="Instructional Coach",
        slug="instructional-coach",
        data_scope=DataScope.SCHOOL,
        mask_teacher_names=True,
    )
    member = upsert_school_member(school=school, email="coach@oak.edu", role=custom_role)

    # Global policy hides student_external_id; dataset policy hides timestamp + specific rows.
    upsert_table_policy(
        school=school,
        role=custom_role,
        dataset_key="all",
        hidden_columns=["student_external_id"],
    )
    upsert_table_policy(
        school=school,
        role=custom_role,
        dataset_key="raw_responses",
        hidden_columns=["timestamp"],
        hidden_row_rules=[
            {"field": "id", "op": "in", "value": ["row-2"]},
            {"field": "department", "op": "eq", "value": "Athletics"},
        ],
    )
    upsert_table_policy(
        school=school,
        role=custom_role,
        dataset_key="secret_table",
        hide_table=True,
    )

    assert can_view_table(member, "raw_responses") is True
    assert can_view_table(member, "secret_table") is False

    rows = [
        {
            "id": "row-1",
            "teacher_id": "t-1",
            "teacher_name": "Jane Doe",
            "teacher_email": "jane@oak.edu",
            "department": "Math",
            "student_external_id": "STU-999",
            "timestamp": "2026-12-01",
            "score": 4.8,
        },
        {
            "id": "row-2",
            "teacher_id": "t-2",
            "teacher_name": "John Smith",
            "teacher_email": "john@oak.edu",
            "department": "Math",
            "student_external_id": "STU-998",
            "timestamp": "2026-12-01",
            "score": 3.2,
        },
        {
            "id": "row-3",
            "teacher_id": "t-3",
            "teacher_name": "Coach Lee",
            "teacher_email": "lee@oak.edu",
            "department": "Athletics",
            "student_external_id": "STU-997",
            "timestamp": "2026-12-01",
            "score": 4.1,
        },
    ]

    assert (
        apply_table_policy(
            rows,
            school_id=school.id,
            role_id=custom_role.id,
            dataset_key="secret_table",
        )
        == []
    )

    filtered = strip_hidden_columns(
        rows,
        school_id=school.id,
        role_id=custom_role.id,
        dataset_key="raw_responses",
    )
    assert [r["id"] for r in filtered] == ["row-1"]
    assert "student_external_id" not in filtered[0]
    assert "timestamp" not in filtered[0]
    assert filtered[0]["score"] == 4.8

    masked = mask_teacher_identity(filtered, mask_teacher_names=custom_role.mask_teacher_names)
    assert masked[0]["teacher_name"] == "Teacher #1"
    assert masked[0]["teacher_email"] == "Teacher #1"
    assert "Jane Doe" not in str(masked)
