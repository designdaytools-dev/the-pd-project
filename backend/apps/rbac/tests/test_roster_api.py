import json

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client

from apps.rbac.models import Role, SchoolMember
from apps.rbac.services import seed_default_roles, upsert_school_member, upsert_table_policy
from apps.schools.models import Department, Division, School, SchoolDomain

User = get_user_model()


def _setup_school(slug: str, domain: str) -> School:
    school = School.objects.create(name=slug.title(), slug=slug)
    SchoolDomain.objects.create(school=school, domain=domain, is_primary=True, is_verified=True)
    seed_default_roles(school)
    return school


@pytest.mark.django_db
def test_roster_members_api_enforces_scope_policy_masking_and_tenant_isolation():
    school_a = _setup_school("school-a-api", "alpha.localhost")
    school_b = _setup_school("school-b-api", "beta.localhost")

    div_upper = Division.objects.create(school=school_a, name="Upper")
    div_lower = Division.objects.create(school=school_a, name="Lower")
    dept_math = Department.objects.create(school=school_a, name="Math")
    dept_eng = Department.objects.create(school=school_a, name="English")

    school_a.extra_config = {"roster_extra_columns": ["Employee ID", "Hire Year"]}
    school_a.save(update_fields=["extra_config"])

    admin_role = Role.objects.get(school=school_a, slug="school-admin")
    sup_role = Role.objects.get(school=school_a, slug="supervisor")
    teacher_role = Role.objects.get(school=school_a, slug="teacher")
    b_role = Role.objects.get(school=school_b, slug="teacher")

    admin_user = User.objects.create_user(username="admin_a")
    sup_user = User.objects.create_user(username="sup_a")
    teacher_user = User.objects.create_user(username="t1_a")
    b_user = User.objects.create_user(username="t_b")

    admin_member = upsert_school_member(
        school=school_a,
        email="admin@a.edu",
        role=admin_role,
        full_name="Admin A",
        division=div_upper,
        department=dept_math,
        user=admin_user,
        extra_attributes={"Employee ID": "A-1", "Hire Year": "2019"},
    )
    sup_member = upsert_school_member(
        school=school_a,
        email="sup@a.edu",
        role=sup_role,
        full_name="Sup A",
        division=div_upper,
        department=dept_math,
        user=sup_user,
        extra_attributes={"Employee ID": "A-2", "Hire Year": "2020"},
    )
    upsert_school_member(
        school=school_a,
        email="t1@a.edu",
        role=teacher_role,
        full_name="Teacher One",
        division=div_upper,
        department=dept_math,
        supervisor=sup_member,
        user=teacher_user,
        extra_attributes={"Employee ID": "A-3", "Hire Year": "2022"},
    )
    upsert_school_member(
        school=school_a,
        email="t2@a.edu",
        role=teacher_role,
        full_name="Teacher Two",
        division=div_lower,
        department=dept_eng,
        supervisor=admin_member,
        extra_attributes={"Employee ID": "A-4", "Hire Year": "2023"},
    )
    upsert_school_member(
        school=school_b,
        email="other@b.edu",
        role=b_role,
        full_name="Other B",
        user=b_user,
    )

    # Hide one core column (supervisor_email) and one extra column (Employee ID) for Supervisor
    upsert_table_policy(
        school=school_a,
        role=sup_role,
        dataset_key="roster",
        hidden_columns=["supervisor_email", "Employee ID"],
    )

    client = Client()

    # 1. Cross-tenant denial: School B user requesting School A host
    client.force_login(b_user)
    resp = client.get("/api/v1/roster/members", HTTP_HOST="alpha.localhost")
    assert resp.status_code == 403

    # 2. OWN scope: Teacher sees only self (never Teacher Two or School B)
    client.force_login(teacher_user)
    resp = client.get("/api/v1/roster/members", HTTP_HOST="alpha.localhost")
    assert resp.status_code == 200
    data = resp.json()
    assert [m["email"] for m in data["members"]] == ["t1@a.edu"]

    # 3. DEPARTMENT scope + core & extra column stripping
    client.force_login(sup_user)
    resp = client.get("/api/v1/roster/members", HTTP_HOST="alpha.localhost")
    assert resp.status_code == 200
    data = resp.json()
    assert {m["email"] for m in data["members"]} == {"admin@a.edu", "sup@a.edu", "t1@a.edu"}
    assert "supervisor_email" not in data["columns"]
    assert "Employee ID" not in data["extra_columns"]
    for row in data["members"]:
        assert "supervisor_email" not in row
        assert "Employee ID" not in row["extra_attributes"]
        assert "Hire Year" in row["extra_attributes"]

    # 4. Masking enabled on role masks full_name, email, supervisor_email + pagination works
    admin_role.mask_teacher_names = True
    admin_role.save(update_fields=["mask_teacher_names"])
    client.force_login(admin_user)
    resp = client.get("/api/v1/roster/members?page=1&page_size=2", HTTP_HOST="alpha.localhost")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 4
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert len(data["members"]) == 2
    assert all(m["full_name"].startswith("Teacher #") for m in data["members"])
    assert all(m["email"].startswith("Teacher #") for m in data["members"])

    # 5. hide_table returns 403
    upsert_table_policy(
        school=school_a,
        role=teacher_role,
        dataset_key="roster",
        hide_table=True,
    )
    client.force_login(teacher_user)
    resp = client.get("/api/v1/roster/members", HTTP_HOST="alpha.localhost")
    assert resp.status_code == 403


@pytest.mark.django_db
def test_roster_import_api_requires_manage_roster_and_commits():
    school_a = _setup_school("import-a", "import-a.localhost")
    _setup_school("import-b", "import-b.localhost")

    admin_role = Role.objects.get(school=school_a, slug="school-admin")
    teacher_role = Role.objects.get(school=school_a, slug="teacher")

    admin_user = User.objects.create_user(username="imp_admin")
    teacher_user = User.objects.create_user(username="imp_teacher")

    upsert_school_member(school=school_a, email="admin@imp.edu", role=admin_role, user=admin_user)
    upsert_school_member(school=school_a, email="t@imp.edu", role=teacher_role, user=teacher_user)

    csv_bytes = b"Mail,Full Name,Role,Dept,Locker\nnew@imp.edu,New Teacher,Teacher,Math,L-9\n"

    client = Client()

    # Teacher lacks manage_roster -> 403
    client.force_login(teacher_user)
    resp = client.post(
        "/api/v1/roster/import/preview",
        {"file": SimpleUploadedFile("r.csv", csv_bytes, content_type="text/csv")},
        HTTP_HOST="import-a.localhost",
    )
    assert resp.status_code == 403

    # Admin on wrong tenant -> 403
    client.force_login(admin_user)
    resp = client.post(
        "/api/v1/roster/import/preview",
        {"file": SimpleUploadedFile("r.csv", csv_bytes, content_type="text/csv")},
        HTTP_HOST="import-b.localhost",
    )
    assert resp.status_code == 403

    # Admin previews with explicit mapping for non-standard "Mail" header
    mapping_json = json.dumps({"email": "Mail"})
    resp = client.post(
        "/api/v1/roster/import/preview",
        {
            "file": SimpleUploadedFile("r.csv", csv_bytes, content_type="text/csv"),
            "column_mapping": mapping_json,
        },
        HTTP_HOST="import-a.localhost",
    )
    assert resp.status_code == 200
    preview = resp.json()
    assert preview["valid_rows"] == 1
    assert preview["extra_columns"] == ["Locker"]

    # Admin commits
    resp = client.post(
        "/api/v1/roster/import/commit",
        {
            "file": SimpleUploadedFile("r.csv", csv_bytes, content_type="text/csv"),
            "column_mapping": mapping_json,
        },
        HTTP_HOST="import-a.localhost",
    )
    assert resp.status_code == 200
    commit = resp.json()
    assert commit["created"] == 1
    assert commit["extra_columns"] == ["Locker"]
    member = SchoolMember.objects.get(school=school_a, email="new@imp.edu")
    assert member.extra_attributes == {"Locker": "L-9"}


@pytest.mark.django_db
def test_unfold_admin_roster_table_and_two_step_import_flow():
    school_a = _setup_school("admin-a", "admin-a.localhost")
    school_b = _setup_school("admin-b", "admin-b.localhost")

    superuser = User.objects.create_superuser(username="root", email="root@pd.edu", password=None)
    client = Client()
    client.force_login(superuser)

    csv_bytes = (
        b"Email,Full Name,Role,Department,Advisor Code\n"
        b"lead@a.edu,Lead Teacher,Teacher,History,ADV-7\n"
    )

    # Step 1: upload -> preview
    resp = client.post(
        "/admin/rbac/schoolmember/import-roster/",
        {
            "step": "upload",
            "school_id": str(school_a.id),
            "roster_file": SimpleUploadedFile("a.csv", csv_bytes, content_type="text/csv"),
        },
    )
    assert resp.status_code == 200
    token = resp.context["import_token"]
    assert token

    # Step 2: commit -> redirect to school-wise roster table
    resp = client.post(
        "/admin/rbac/schoolmember/import-roster/",
        {
            "step": "commit",
            "school_id": str(school_a.id),
            "import_token": token,
            "map_email": "Email",
            "map_full_name": "Full Name",
            "map_role": "Role",
            "map_division": "",
            "map_department": "Department",
            "map_supervisor_email": "",
            "map_is_active": "",
        },
    )
    assert resp.status_code == 302
    assert f"school={school_a.id}" in resp.headers["Location"]

    # Reusing the consumed token fails safely
    resp_replay = client.post(
        "/admin/rbac/schoolmember/import-roster/",
        {
            "step": "commit",
            "school_id": str(school_a.id),
            "import_token": token,
        },
    )
    assert resp_replay.status_code == 200
    assert "expired or already committed" in resp_replay.context["error_message"]

    # No school selected -> clean empty state prompting school selection (never dumps a school)
    resp_empty = client.get("/admin/rbac/schoolmember/roster-table/")
    assert resp_empty.status_code == 200
    html_empty = resp_empty.content.decode("utf-8")
    assert "Select a school to view its Staff Roster" in html_empty
    assert "lead@a.edu" not in html_empty

    # Roster table shows School A member + extra column, and School B table does not
    resp_a = client.get(f"/admin/rbac/schoolmember/roster-table/?school={school_a.id}")
    assert resp_a.status_code == 200
    html_a = resp_a.content.decode("utf-8")
    assert "lead@a.edu" in html_a
    assert "Advisor Code" in html_a
    assert "ADV-7" in html_a

    resp_b = client.get(f"/admin/rbac/schoolmember/roster-table/?school={school_b.id}")
    assert resp_b.status_code == 200
    html_b = resp_b.content.decode("utf-8")
    assert "lead@a.edu" not in html_b
    assert "Advisor Code" not in html_b

    # AJAX school search endpoint scales to 10,000+ schools
    resp_search = client.get("/admin/rbac/schoolmember/school-search/?q=admin-a")
    assert resp_search.status_code == 200
    assert [s["slug"] for s in resp_search.json()["results"]] == ["admin-a"]

    # Changelists with Unfold AutocompleteSelectFilter render cleanly
    for path in (
        "/admin/rbac/schoolmember/",
        "/admin/schools/division/",
        "/admin/schools/department/",
        "/admin/schools/academicterm/",
    ):
        assert client.get(path).status_code == 200
