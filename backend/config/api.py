from django.core.cache import cache
from django.db import DatabaseError, connection
from django.http import HttpRequest
from ninja import NinjaAPI, Schema

from apps.accounts.api import access_codes_router
from apps.accounts.api import router as auth_router
from apps.rbac.api import roles_router
from apps.rbac.api import router as roster_router
from apps.schools.api import admin_router as schools_admin_router
from apps.schools.api import router as schools_router
from common.errors import RuleViolation

api = NinjaAPI(title="The PD Project API", version="1.0.0", urls_namespace="api-v1")
api.add_router("/auth", auth_router)
api.add_router("/accounts/access-codes", access_codes_router)
api.add_router("/schools", schools_router)
api.add_router("/schools/admin", schools_admin_router)
api.add_router("/roster", roster_router)
api.add_router("/rbac", roles_router)


@api.exception_handler(RuleViolation)
def handle_rule_violation(request: HttpRequest, exc: RuleViolation):
    return api.create_response(
        request,
        {"code": exc.code, "detail": exc.message},
        status=exc.status_code,
    )


class HealthSchema(Schema):
    status: str
    database: bool
    cache: bool


def _check_database() -> bool:
    try:
        connection.ensure_connection()
    except DatabaseError:
        return False
    return True


def _check_cache() -> bool:
    try:
        cache.set("health:ping", "1", timeout=5)
        return cache.get("health:ping") == "1"
    except Exception:
        return False


@api.get("/health", response={200: HealthSchema, 503: HealthSchema}, auth=None)
def health_check(request: HttpRequest):
    db_ok = _check_database()
    cache_ok = _check_cache()
    if db_ok and cache_ok:
        return 200, {"status": "ok", "database": True, "cache": True}
    return 503, {"status": "degraded", "database": db_ok, "cache": cache_ok}
