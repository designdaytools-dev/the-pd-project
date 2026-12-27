import pytest
from django.core.cache import cache
from django.db import IntegrityError

from apps.schools.models import School, SchoolDomain
from apps.schools.selectors import get_school_by_domain
from apps.schools.services import invalidate_school_domains_cache


@pytest.mark.django_db
def test_domain_normalization_and_lookup() -> None:
    cache.clear()
    school = School.objects.create(name="Crystal Springs", slug="crystal-springs")
    domain = SchoolDomain.objects.create(
        school=school,
        domain="  CrystalSprings.Localhost:8000. ",
        is_primary=True,
    )

    assert domain.domain == "crystalsprings.localhost"
    resolved = get_school_by_domain("CRYSTALSPRINGS.LOCALHOST:8000")
    assert resolved is not None
    assert resolved.id == school.id


@pytest.mark.django_db
def test_inactive_school_not_resolved_and_cache_invalidates() -> None:
    cache.clear()
    school = School.objects.create(name="Crystal Springs", slug="crystal-springs")
    SchoolDomain.objects.create(
        school=school,
        domain="crystalsprings.localhost",
        is_primary=True,
    )

    assert get_school_by_domain("crystalsprings.localhost") is not None

    school.is_active = False
    school.save(update_fields=["is_active"])
    invalidate_school_domains_cache(school)

    assert get_school_by_domain("crystalsprings.localhost") is None


@pytest.mark.django_db
def test_single_primary_domain_per_school_constraint() -> None:
    school = School.objects.create(name="Crystal Springs", slug="crystal-springs")
    SchoolDomain.objects.create(school=school, domain="a.localhost", is_primary=True)

    with pytest.raises(IntegrityError):
        SchoolDomain.objects.create(school=school, domain="b.localhost", is_primary=True)
