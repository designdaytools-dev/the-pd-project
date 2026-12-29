from uuid import UUID

from django.core.cache import cache
from django.db.models import QuerySet

from apps.schools.models import (
    PlatformBillingProfile,
    School,
    SchoolDomain,
    SchoolInvoice,
    normalize_domain_value,
)
from apps.schools.services import domain_cache_key, school_cache_key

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
        cached_school = cache.get(school_cache_key(cached_school_id))
        if isinstance(cached_school, School) and cached_school.is_active:
            return cached_school
        school = School.objects.filter(id=cached_school_id, is_active=True).first()
        if school is not None:
            cache.set(
                school_cache_key(cached_school_id),
                school,
                timeout=DOMAIN_CACHE_TTL_SECONDS,
            )
            return school

    record = (
        SchoolDomain.objects.select_related("school")
        .filter(domain=normalized, school__is_active=True)
        .first()
    )
    if record is None:
        cache.set(cache_key, _CACHE_MISS_SENTINEL, timeout=DOMAIN_CACHE_TTL_SECONDS)
        return None

    school_id_str = str(record.school_id)
    cache.set(cache_key, school_id_str, timeout=DOMAIN_CACHE_TTL_SECONDS)
    cache.set(school_cache_key(school_id_str), record.school, timeout=DOMAIN_CACHE_TTL_SECONDS)
    return record.school


def get_platform_billing_profile() -> PlatformBillingProfile:
    return PlatformBillingProfile.load()


def list_visible_school_invoices(*, school: School) -> QuerySet[SchoolInvoice]:
    return SchoolInvoice.objects.filter(school=school).exclude(status=SchoolInvoice.Status.DRAFT)


def get_visible_school_invoice(*, school: School, invoice_id: UUID) -> SchoolInvoice | None:
    return (
        SchoolInvoice.objects.select_related("school")
        .filter(school=school, id=invoice_id)
        .exclude(status=SchoolInvoice.Status.DRAFT)
        .first()
    )
