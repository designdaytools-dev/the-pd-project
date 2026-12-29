import pytest
from django.core.cache import cache
from django.test import Client

from apps.schools.models import School, SchoolDomain


@pytest.mark.django_db
def test_current_school_returns_public_branding_only(client: Client) -> None:
    cache.clear()
    school = School.objects.create(
        name="Crystal Springs Uplands School",
        slug="crystal-springs",
        allowed_email_domains=["crystal.org"],
        extra_config={"internal_note": "do-not-leak"},
    )
    SchoolDomain.objects.create(
        school=school,
        domain="crystalsprings.localhost",
        is_primary=True,
        is_verified=True,
    )

    response = client.get("/api/v1/schools/current", HTTP_HOST="crystalsprings.localhost:8000")

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "id": str(school.id),
        "name": "Crystal Springs Uplands School",
        "slug": "crystal-springs",
        "logo_url": None,
        "timezone": "America/Los_Angeles",
        "engine_version": "v1",
        "sso_provider": "google",
        "allow_access_code_login": True,
        "billing_status": "ACTIVE",
    }
    assert "extra_config" not in payload
    assert "allowed_email_domains" not in payload
    assert "feature_flags" not in payload
    assert "plan_name" not in payload
    assert "billing_contact_email" not in payload
    assert "billing_note" not in payload


@pytest.mark.django_db
def test_current_school_404_for_unknown_or_inactive_domain(client: Client) -> None:
    cache.clear()
    inactive = School.objects.create(name="Archived School", slug="archived", is_active=False)
    SchoolDomain.objects.create(school=inactive, domain="archived.localhost", is_primary=True)

    unknown_res = client.get("/api/v1/schools/current", HTTP_HOST="unknown.localhost:8000")
    inactive_res = client.get("/api/v1/schools/current", HTTP_HOST="archived.localhost:8000")

    assert unknown_res.status_code == 404
    assert unknown_res.json()["code"] == "school_not_found"
    assert inactive_res.status_code == 404
