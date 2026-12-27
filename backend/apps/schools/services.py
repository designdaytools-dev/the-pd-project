from collections.abc import Iterable

from django.core.cache import cache

from apps.schools.models import School, normalize_domain_value

DOMAIN_CACHE_PREFIX = "school:domain:"


def domain_cache_key(host: str) -> str:
    return f"{DOMAIN_CACHE_PREFIX}{normalize_domain_value(host)}"


def invalidate_domain_cache(domains: Iterable[str]) -> None:
    keys = [domain_cache_key(d) for d in domains if normalize_domain_value(d)]
    if keys:
        cache.delete_many(keys)


def invalidate_school_domains_cache(school: School) -> None:
    domains = list(school.domains.values_list("domain", flat=True))
    invalidate_domain_cache(domains)
