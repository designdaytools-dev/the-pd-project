from django.core.cache import cache

from apps.schools.models import School, SchoolDomain, normalize_domain_value
from apps.schools.services import domain_cache_key

DOMAIN_CACHE_TTL_SECONDS = 60
_CACHE_MISS_SENTINEL = "__miss__"


def get_school_by_domain(host: str) -> School | None:
    normalized = normalize_domain_value(host)
    if not normalized:
        return None

    cache_key = domain_cache_key(normalized)
    cached_school_id = cache.get(cache_key)
    if cached_school_id == _CACHE_MISS_SENTINEL:
        return None
    if isinstance(cached_school_id, str):
        school = School.objects.filter(id=cached_school_id, is_active=True).first()
        if school is not None:
            return school

    record = (
        SchoolDomain.objects.select_related("school")
        .filter(domain=normalized, school__is_active=True)
        .first()
    )
    if record is None:
        cache.set(cache_key, _CACHE_MISS_SENTINEL, timeout=DOMAIN_CACHE_TTL_SECONDS)
        return None

    cache.set(cache_key, str(record.school_id), timeout=DOMAIN_CACHE_TTL_SECONDS)
    return record.school
