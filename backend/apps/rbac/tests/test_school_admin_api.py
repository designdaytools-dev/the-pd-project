import json

import pytest
from django.core.cache import cache
from django.test import Client

from apps.accounts import services as auth_services
from apps.rbac.models import Role
from apps.rbac.services import seed_default_roles, upsert_school_member
from apps.schools.models import School, SchoolDomain


def _setup_school_and_admin(slug: str, domain: str):
    school = School.objects.create(
        name=f"School {slug}",
        slug=slug,
        allow_access_code_login=True,
    )
    SchoolDomain.objects.create(school=school, domain=domain, is_primary=True, is_verified=True)
    seed_default_roles(school)
    admin_role = Role.objects.get(school=school, slug="school-admin")
    teacher_role = Role.objects.get(school=school, slug="teacher")
    admin_member = upsert_school_member(
        school=school,
        email=f"admin@{slug}.edu",
        full_name="School Admin",
        role=admin_role,
    )
    return school, admin_member, teacher_role


def _login_client(member, domain: str) -> tuple[Client, str]:
    generated = auth_services.generate_access_code(member=member)
    client = Client()
    client.get("/api/v1/schools/current", HTTP_HOST=domain)
    csrf = client.cookies["csrftoken"].value
    res = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code}),
        content_type="application/json",
        HTTP_HOST=domain,
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert res.status_code == 200
    return client, client.cookies["csrftoken"].value


@pytest.mark.django_db
def test_school_admin_staff_crud_and_access_codes():
    cache.clear()
    school, admin_member, teacher_role = _setup_school_and_admin("adm1", "adm1.localhost")
    client, csrf = _login_client(admin_member, "adm1.localhost")

    # 1. Roster options & create staff
    opt_res = client.get("/api/v1/roster/options", HTTP_HOST="adm1.localhost")
    assert opt_res.status_code == 200
    assert len(opt_res.json()["roles"]) >= 2

    create_res = client.post(
        "/api/v1/roster/members",
        data=json.dumps(
            {
                "email": "newteacher@adm1.edu",
                "full_name": "New Teacher",
                "role_id": str(teacher_role.id),
                "is_active": True,
            }
        ),
        content_type="application/json",
        HTTP_HOST="adm1.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert create_res.status_code == 200
    created_id = create_res.json()["id"]

    # Cannot deactivate self
    self_deact = client.patch(
        f"/api/v1/roster/members/{admin_member.id}",
        data=json.dumps({"is_active": False}),
        content_type="application/json",
        HTTP_HOST="adm1.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert self_deact.status_code == 400

    # 2. Generate, list, and revoke backup access codes
    gen_res = client.post(
        "/api/v1/accounts/access-codes/generate",
        data=json.dumps({"member_ids": [created_id], "ttl_hours": 24}),
        content_type="application/json",
        HTTP_HOST="adm1.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert gen_res.status_code == 200
    generated_codes = gen_res.json()["codes"]
    assert len(generated_codes) == 1
    code_id = generated_codes[0]["id"]

    list_res = client.get("/api/v1/accounts/access-codes", HTTP_HOST="adm1.localhost")
    assert list_res.status_code == 200
    assert any(c["id"] == code_id and c["status"] == "active" for c in list_res.json()["codes"])

    revoke_res = client.delete(
        f"/api/v1/accounts/access-codes/{code_id}",
        HTTP_HOST="adm1.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert revoke_res.status_code == 200


@pytest.mark.django_db
def test_school_admin_roles_clamping_and_school_setup():
    cache.clear()
    school, admin_member, _ = _setup_school_and_admin("adm2", "adm2.localhost")
    school.feature_flags["goals"] = False
    school.save(update_fields=["feature_flags"])
    client, csrf = _login_client(admin_member, "adm2.localhost")

    # Create role attempting to enable edit_raw_responses & disabled school flag 'goals'
    role_res = client.post(
        "/api/v1/rbac/roles",
        data=json.dumps(
            {
                "name": "Coach",
                "description": "Instructional coach",
                "data_scope": "DEPARTMENT",
                "mask_teacher_names": False,
                "module_permissions": {
                    "insights": True,
                    "goals": True,
                    "edit_raw_responses": True,
                },
            }
        ),
        content_type="application/json",
        HTTP_HOST="adm2.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert role_res.status_code == 200
    role_data = role_res.json()
    assert role_data["module_permissions"]["edit_raw_responses"] is False
    assert role_data["module_permissions"]["goals"] is False
    assert role_data["module_permissions"]["insights"] is True

    # Delete custom role
    del_res = client.delete(
        f"/api/v1/rbac/roles/{role_data['id']}",
        HTTP_HOST="adm2.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert del_res.status_code == 200

    # School setup: division, department, term, settings
    div_res = client.post(
        "/api/v1/schools/admin/divisions",
        data=json.dumps({"name": "Upper School"}),
        content_type="application/json",
        HTTP_HOST="adm2.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert div_res.status_code == 200

    dept_res = client.post(
        "/api/v1/schools/admin/departments",
        data=json.dumps({"name": "Mathematics"}),
        content_type="application/json",
        HTTP_HOST="adm2.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert dept_res.status_code == 200

    term_res = client.post(
        "/api/v1/schools/admin/terms",
        data=json.dumps({"name": "Spring 2026", "is_current": True}),
        content_type="application/json",
        HTTP_HOST="adm2.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert term_res.status_code == 200

    settings_res = client.patch(
        "/api/v1/schools/admin/settings",
        data=json.dumps(
            {
                "timezone": "America/New_York",
                "allow_access_code_login": True,
                "allowed_email_domains": ["adm2.edu"],
            }
        ),
        content_type="application/json",
        HTTP_HOST="adm2.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert settings_res.status_code == 200
    body = settings_res.json()
    assert body["timezone"] == "America/New_York"
    assert len(body["divisions"]) == 1
    assert len(body["departments"]) == 1
    assert len(body["terms"]) == 1
