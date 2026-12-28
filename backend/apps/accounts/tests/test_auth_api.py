import secrets
from urllib.parse import parse_qs, urlparse

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client

from apps.accounts import services as auth_services
from apps.rbac.models import Role
from apps.rbac.services import seed_default_roles, upsert_school_member
from apps.schools.models import School, SchoolDomain

User = get_user_model()


def _create_school(slug: str, domain: str, **kwargs) -> School:
    school = School.objects.create(name=slug.replace("-", " ").title(), slug=slug, **kwargs)
    SchoolDomain.objects.create(school=school, domain=domain, is_primary=True, is_verified=True)
    seed_default_roles(school)
    return school


def _start_google_flow(client: Client, host: str) -> str:
    res = client.get("/api/v1/auth/google/start", HTTP_HOST=host)
    assert res.status_code == 302
    parsed = urlparse(res["Location"])
    assert parsed.netloc == "accounts.google.com"
    qs = parse_qs(parsed.query)
    return qs["state"][0]


def _configure_google_oauth(settings) -> None:
    settings.GOOGLE_CLIENT_ID = "test-client-id"
    settings.GOOGLE_CLIENT_SECRET = secrets.token_hex(16)


@pytest.mark.django_db
def test_google_sso_happy_path_me_cross_tenant_and_logout(settings, monkeypatch):
    cache.clear()
    _configure_google_oauth(settings)

    school_a = _create_school(
        "sso-a",
        "ssoa.localhost",
        allowed_email_domains=["crystalsprings.org"],
    )
    school_b = _create_school(
        "sso-b",
        "ssob.localhost",
        allowed_email_domains=["other.org"],
    )
    role_a = Role.objects.get(school=school_a, slug="teacher")
    role_b = Role.objects.get(school=school_b, slug="teacher")

    member_a = upsert_school_member(
        school=school_a,
        email="jane@crystalsprings.org",
        role=role_a,
        full_name="Jane Teacher",
    )

    monkeypatch.setattr(
        auth_services,
        "_exchange_google_code",
        lambda *, code, redirect_uri: {"access_token": "tok-123"},
    )
    monkeypatch.setattr(
        auth_services,
        "_fetch_google_userinfo",
        lambda *, access_token: {
            "email": "jane@crystalsprings.org",
            "email_verified": True,
            "hd": "crystalsprings.org",
            "name": "Jane Teacher",
        },
    )

    client = Client()
    state = _start_google_flow(client, "ssoa.localhost")

    cb_res = client.get(
        f"/api/v1/auth/google/callback?code=auth-code-1&state={state}",
        HTTP_HOST="ssoa.localhost",
    )
    assert cb_res.status_code == 302
    assert cb_res["Location"] == "/dashboard"

    # /me works on School A
    me_res = client.get("/api/v1/auth/me", HTTP_HOST="ssoa.localhost")
    assert me_res.status_code == 200
    data = me_res.json()
    assert data["member"]["email"] == "jane@crystalsprings.org"
    assert data["school"]["slug"] == "sso-a"
    assert data["module_permissions"]["insights"] is True

    # Same User in School B must still be rejected when session is bound to School A
    member_a.refresh_from_db()
    upsert_school_member(
        school=school_b,
        email="jane@other.org",
        role=role_b,
        user=member_a.user,
    )
    cross_me = client.get("/api/v1/auth/me", HTTP_HOST="ssob.localhost")
    assert cross_me.status_code == 403
    assert cross_me.json()["code"] == "tenant_mismatch"

    # Logout clears session
    logout_res = client.post("/api/v1/auth/logout", HTTP_HOST="ssoa.localhost")
    assert logout_res.status_code == 200
    assert logout_res.json() == {"ok": True}

    after_logout = client.get("/api/v1/auth/me", HTTP_HOST="ssoa.localhost")
    assert after_logout.status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("userinfo", "expected_error"),
    [
        (
            {
                "email": "jane@crystalsprings.org",
                "email_verified": False,
                "hd": "crystalsprings.org",
            },
            "email_not_verified",
        ),
        (
            {
                "email": "jane@gmail.com",
                "email_verified": True,
                "hd": "",
            },
            "domain_not_allowed",
        ),
        (
            {
                "email": "unknown@crystalsprings.org",
                "email_verified": True,
                "hd": "crystalsprings.org",
            },
            "member_not_found",
        ),
    ],
)
def test_google_sso_rejections(settings, monkeypatch, userinfo, expected_error):
    cache.clear()
    _configure_google_oauth(settings)

    school = _create_school(
        "sso-rej",
        "ssorej.localhost",
        allowed_email_domains=["crystalsprings.org"],
    )
    role = Role.objects.get(school=school, slug="teacher")
    upsert_school_member(school=school, email="jane@crystalsprings.org", role=role)

    monkeypatch.setattr(
        auth_services,
        "_exchange_google_code",
        lambda *, code, redirect_uri: {"access_token": "tok-123"},
    )
    monkeypatch.setattr(
        auth_services,
        "_fetch_google_userinfo",
        lambda *, access_token: userinfo,
    )

    client = Client()
    state = _start_google_flow(client, "ssorej.localhost")
    res = client.get(
        f"/api/v1/auth/google/callback?code=c1&state={state}",
        HTTP_HOST="ssorej.localhost",
    )
    assert res.status_code == 302
    assert f"error={expected_error}" in res["Location"]


@pytest.mark.django_db
def test_google_sso_cross_school_state_and_disabled_provider(settings):
    cache.clear()
    _configure_google_oauth(settings)

    _create_school("state-a", "statea.localhost")
    _create_school("state-b", "stateb.localhost")
    _create_school(
        "code-only",
        "codeonly.localhost",
        sso_provider=School.SsoProvider.ACCESS_CODE_ONLY,
    )

    client = Client()
    state_a = _start_google_flow(client, "statea.localhost")
    # Replay School A's OAuth state on School B's host
    cross_cb = client.get(
        f"/api/v1/auth/google/callback?code=c1&state={state_a}",
        HTTP_HOST="stateb.localhost",
    )
    assert cross_cb.status_code == 302
    assert "error=invalid_oauth_state" in cross_cb["Location"]

    # School with access_code_only redirects to /login?error=sso_not_enabled
    disabled_start = client.get("/api/v1/auth/google/start", HTTP_HOST="codeonly.localhost")
    assert disabled_start.status_code == 302
    assert "error=sso_not_enabled" in disabled_start["Location"]


@pytest.mark.django_db
def test_auth_me_intersects_school_feature_flags_and_granular_admin_permissions():
    cache.clear()
    school = _create_school("flags-school", "flags.localhost")
    school.feature_flags["insights"] = False
    school.feature_flags["import_surveys"] = False
    school.feature_flags["manage_access_codes"] = True
    school.feature_flags["manage_roster"] = True
    school.save(update_fields=["feature_flags"])

    admin_role = Role.objects.get(school=school, slug="school-admin")
    member = upsert_school_member(school=school, email="admin@flags.edu", role=admin_role)
    generated = auth_services.generate_access_code(member=member)

    client = Client()
    client.get("/api/v1/schools/current", HTTP_HOST="flags.localhost")
    csrf = client.cookies["csrftoken"].value
    login_res = client.post(
        "/api/v1/auth/access-code",
        data={"code": generated.raw_code},
        content_type="application/json",
        HTTP_HOST="flags.localhost",
        HTTP_X_CSRFTOKEN=csrf,
    )
    assert login_res.status_code == 200

    me_res = client.get("/api/v1/auth/me", HTTP_HOST="flags.localhost")
    assert me_res.status_code == 200
    perms = me_res.json()["module_permissions"]
    assert perms["insights"] is False
    assert perms["import_surveys"] is False
    assert perms["manage_roster"] is True
    assert perms["manage_access_codes"] is True
