import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client

from apps.rbac.models import DataScope, Role, RoleColumnPolicy, SchoolMember
from apps.rbac.selectors import get_active_member_by_email, get_school_roles
from apps.rbac.services import seed_default_roles, upsert_school_member, upsert_table_policy
from apps.schools.models import Department, Division, School
from common.errors import RuleViolation


@pytest.mark.django_db
def test_seed_default_roles_order_and_idempotency() -> None:
    school = School.objects.create(name="Crystal Springs", slug="crystal-springs")

    first = seed_default_roles(school)
    second = seed_default_roles(school)

    assert [r.slug for r in first] == [
        "school-admin",
        "division-head",
        "supervisor",
        "department-chair",
        "teacher",
    ]
    assert [r.id for r in first] == [r.id for r in second]
    assert [r.slug for r in get_school_roles(school_id=school.id)] == [
        "school-admin",
        "division-head",
        "supervisor",
        "department-chair",
        "teacher",
    ]

    school_admin = first[0]
    assert school_admin.data_scope == DataScope.SCHOOL
    assert school_admin.module_permissions["manage_roles"] is True
    assert school_admin.module_permissions["manage_roster"] is True
    assert RoleColumnPolicy.objects.filter(school=school, role=school_admin).exists()


@pytest.mark.django_db
def test_upsert_member_normalizes_email_and_enforces_same_school() -> None:
    school_a = School.objects.create(name="School A", slug="school-a")
    school_b = School.objects.create(name="School B", slug="school-b")
    roles_a = {r.slug: r for r in seed_default_roles(school_a)}
    roles_b = {r.slug: r for r in seed_default_roles(school_b)}
    dept_a = Department.objects.create(school=school_a, name="Math")
    dept_b = Department.objects.create(school=school_b, name="Science")
    div_b = Division.objects.create(school=school_b, name="Upper")

    member = upsert_school_member(
        school=school_a,
        email="  Admin@SchoolA.EDU ",
        role=roles_a["school-admin"],
        full_name="Lead Admin",
        department=dept_a,
    )
    assert member.email == "admin@schoola.edu"
    resolved = get_active_member_by_email(school_id=school_a.id, email="ADMIN@SCHOOLA.EDU")
    assert resolved is not None and resolved.id == member.id
    assert get_active_member_by_email(school_id=school_b.id, email="admin@schoola.edu") is None

    with pytest.raises(RuleViolation) as role_err:
        upsert_school_member(school=school_a, email="x@schoola.edu", role=roles_b["teacher"])
    assert role_err.value.code == "cross_tenant_role"

    with pytest.raises(RuleViolation) as dept_err:
        upsert_school_member(
            school=school_a,
            email="x@schoola.edu",
            role=roles_a["teacher"],
            department=dept_b,
        )
    assert dept_err.value.code == "cross_tenant_department"

    with pytest.raises(RuleViolation) as div_err:
        upsert_school_member(
            school=school_a,
            email="x@schoola.edu",
            role=roles_a["teacher"],
            division=div_b,
        )
    assert div_err.value.code == "cross_tenant_division"


@pytest.mark.django_db
def test_model_constraints_and_policy_validation() -> None:
    school_a = School.objects.create(name="School A", slug="school-a")
    school_b = School.objects.create(name="School B", slug="school-b")
    role_a = Role.objects.create(school=school_a, name="Coach", slug="coach")

    with pytest.raises(IntegrityError), transaction.atomic():
        Role.objects.create(school=school_a, name="Coach Dup", slug="coach")

    # Same slug in another school is allowed.
    role_b = Role.objects.create(school=school_b, name="Coach", slug="coach")
    assert role_b.school_id == school_b.id

    invalid_member = SchoolMember(school=school_a, email="t@a.edu", role=role_b)
    with pytest.raises(ValidationError):
        invalid_member.full_clean()

    with pytest.raises(RuleViolation):
        upsert_table_policy(
            school=school_a,
            role=role_a,
            dataset_key="raw_responses",
            hidden_row_rules=[{"field": "id", "op": "exec", "value": "1"}],
        )


@pytest.mark.django_db
def test_unfold_rbac_admin_pages_and_sidebar_render() -> None:
    user_model = get_user_model()
    admin_user = user_model.objects.create_superuser(
        username="superadmin",
        email="super@example.com",
        password=None,
    )
    client = Client()
    client.force_login(admin_user)

    for url in (
        "/admin/rbac/role/add/",
        "/admin/rbac/rolecolumnpolicy/add/",
        "/admin/rbac/schoolmember/add/",
    ):
        response = client.get(url)
        assert response.status_code == 200
        body = response.content.decode()
        assert "Schools &amp; Tenancy" in body or "Schools & Tenancy" in body
        assert "Roles &amp; Access Control" in body or "Roles & Access Control" in body
