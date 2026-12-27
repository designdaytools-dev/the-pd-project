import json
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from apps.accounts.models import AccessCode
from apps.accounts.services import generate_access_code, generate_bulk_access_codes
from apps.rbac.models import Role
from apps.rbac.services import seed_default_roles, upsert_school_member
from apps.schools.models import School, SchoolDomain
from common.errors import RuleViolation

User = get_user_model()


def _create_school(slug: str, domain: str, **kwargs) -> School:
    school = School.objects.create(name=slug.replace("-", " ").title(), slug=slug, **kwargs)
    SchoolDomain.objects.create(school=school, domain=domain, is_primary=True, is_verified=True)
    seed_default_roles(school)
    return school


@pytest.mark.django_db
def test_access_code_redeem_single_use_expiry_and_cross_tenant():
    cache.clear()
    school_a = _create_school("alpha-codes", "alpha.localhost")
    _create_school("beta-codes", "beta.localhost")
    role_a = Role.objects.get(school=school_a, slug="teacher")

    member_a = upsert_school_member(
        school=school_a,
        email="teacher@alpha.edu",
        role=role_a,
        full_name="Alice Alpha",
    )
    generated = generate_access_code(member=member_a)
    assert generated.access_code.code_hash != generated.raw_code
    assert generated.access_code.code_prefix == generated.raw_code.replace("-", "")[:4]

    client = Client()

    # Cross-tenant: School A code must not work on School B host
    cross_res = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code}),
        content_type="application/json",
        HTTP_HOST="beta.localhost",
    )
    assert cross_res.status_code == 401

    # Happy path on School A (accepts lowercase without hyphen)
    ok_res = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code.lower().replace("-", "")}),
        content_type="application/json",
        HTTP_HOST="alpha.localhost",
    )
    assert ok_res.status_code == 200
    body = ok_res.json()
    assert body["member"]["email"] == "teacher@alpha.edu"
    assert body["school"]["slug"] == "alpha-codes"
    assert body["csrf_token"]

    generated.access_code.refresh_from_db()
    assert generated.access_code.used_at is not None

    # Replay of single-use code is rejected
    replay_res = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code}),
        content_type="application/json",
        HTTP_HOST="alpha.localhost",
    )
    assert replay_res.status_code == 401

    # Expired code is rejected
    expired = generate_access_code(member=member_a)
    AccessCode.objects.filter(pk=expired.access_code.pk).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )
    exp_res = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": expired.raw_code}),
        content_type="application/json",
        HTTP_HOST="alpha.localhost",
    )
    assert exp_res.status_code == 401


@pytest.mark.django_db
def test_access_code_rate_limit_and_disabled_flag():
    cache.clear()
    school = _create_school("limit-school", "limit.localhost")
    client = Client()

    for _ in range(5):
        res = client.post(
            "/api/v1/auth/access-code",
            data=json.dumps({"code": "WRONG-1234"}),
            content_type="application/json",
            HTTP_HOST="limit.localhost",
        )
        assert res.status_code == 401

    blocked = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": "WRONG-1234"}),
        content_type="application/json",
        HTTP_HOST="limit.localhost",
    )
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "rate_limited"

    school.allow_access_code_login = False
    school.save(update_fields=["allow_access_code_login"])
    disabled = client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": "ANY-CODE"}),
        content_type="application/json",
        HTTP_HOST="limit.localhost",
    )
    assert disabled.status_code == 403
    assert disabled.json()["code"] == "access_code_disabled"


@pytest.mark.django_db
def test_access_code_csrf_enforced():
    cache.clear()
    school = _create_school("csrf-school", "csrf.localhost")
    role = Role.objects.get(school=school, slug="teacher")
    member = upsert_school_member(school=school, email="t@csrf.edu", role=role)
    generated = generate_access_code(member=member)

    csrf_client = Client(enforce_csrf_checks=True)
    missing_csrf = csrf_client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code}),
        content_type="application/json",
        HTTP_HOST="csrf.localhost",
    )
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["code"] == "csrf_failed"

    # Fetch portal to obtain csrftoken cookie, then send X-CSRFToken header
    portal_res = csrf_client.get("/api/v1/schools/current", HTTP_HOST="csrf.localhost")
    assert portal_res.status_code == 200
    csrf_token = csrf_client.cookies["csrftoken"].value

    ok_res = csrf_client.post(
        "/api/v1/auth/access-code",
        data=json.dumps({"code": generated.raw_code}),
        content_type="application/json",
        HTTP_HOST="csrf.localhost",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    assert ok_res.status_code == 200


@pytest.mark.django_db
def test_bulk_generation_and_admin_generate_view():
    school_a = _create_school("bulk-a", "bulka.localhost")
    school_b = _create_school("bulk-b", "bulkb.localhost")
    role_a = Role.objects.get(school=school_a, slug="teacher")
    role_b = Role.objects.get(school=school_b, slug="teacher")

    m1 = upsert_school_member(school=school_a, email="m1@a.edu", role=role_a, full_name="M1")
    m2 = upsert_school_member(school=school_a, email="m2@a.edu", role=role_a, full_name="M2")
    mb = upsert_school_member(school=school_b, email="mb@b.edu", role=role_b, full_name="MB")

    with pytest.raises(RuleViolation):
        generate_bulk_access_codes(school=school_a, members=[m1, mb])

    generated = generate_bulk_access_codes(school=school_a, members=[m1, m2])
    assert len(generated) == 2

    staff = User.objects.create_superuser("superadmin", "admin@pd.dev", "pass1234!")
    client = Client()
    client.force_login(staff)

    get_res = client.get("/admin/accounts/accesscode/generate/")
    assert get_res.status_code == 200

    school_search = client.get("/admin/accounts/accesscode/school-search/?q=bulk-a")
    assert school_search.status_code == 200
    assert school_search.json()["results"][0]["id"] == str(school_a.id)

    search_res = client.get(
        f"/admin/accounts/accesscode/member-search/?school_id={school_a.id}&q=m1"
    )
    assert search_res.status_code == 200
    items = search_res.json()["results"]
    assert len(items) == 1
    assert items[0]["id"] == str(m1.id)

    post_res = client.post(
        "/admin/accounts/accesscode/generate/",
        data={"mode": "bulk", "school": str(school_a.id), "ttl_hours": "24"},
    )
    assert post_res.status_code == 200
    assert b"Generated Codes (Shown Once)" in post_res.content
