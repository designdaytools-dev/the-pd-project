from collections.abc import Iterable

from django.core.cache import cache

from apps.schools.models import School, normalize_domain_value

DOMAIN_CACHE_PREFIX = "school:domain:"
SCHOOL_CACHE_PREFIX = "school:id:"


def domain_cache_key(host: str) -> str:
    return f"{DOMAIN_CACHE_PREFIX}{normalize_domain_value(host)}"


def school_cache_key(school_id: str) -> str:
    return f"{SCHOOL_CACHE_PREFIX}{school_id}"


def invalidate_domain_cache(domains: Iterable[str]) -> None:
    keys = [domain_cache_key(d) for d in domains if normalize_domain_value(d)]
    if keys:
        cache.delete_many(keys)


def invalidate_school_domains_cache(school: School) -> None:
    domains = list(school.domains.values_list("domain", flat=True))
    keys = [domain_cache_key(d) for d in domains if normalize_domain_value(d)]
    keys.append(school_cache_key(str(school.id)))
    cache.delete_many(keys)
