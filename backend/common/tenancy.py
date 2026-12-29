from collections.abc import Callable

from django.core.exceptions import DisallowedHost
from django.http import HttpRequest, HttpResponse, JsonResponse

from apps.schools.models import School
from apps.schools.selectors import get_school_by_domain

_SAFE_READ_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
_PLATFORM_EXEMPT_PATHS = frozenset({"/api/v1/health", "/api/v1/openapi.json"})


class SchoolTenantMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        try:
            host = request.get_host()
        except DisallowedHost:
            host = ""
        request.school = get_school_by_domain(host)
        return self.get_response(request)


class SchoolBillingLockMiddleware:
    """Enforces instant tenant-wide SUSPENDED and READ_ONLY API gates on /api/v1/*."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not request.path.startswith("/api/v1/"):
            return self.get_response(request)

        school: School | None = getattr(request, "school", None)
        if school is None:
            return self.get_response(request)

        path = request.path.rstrip("/")
        method = request.method.upper()

        if path in _PLATFORM_EXEMPT_PATHS:
            return self.get_response(request)

        status = school.billing_status
        if status == School.BillingStatus.SUSPENDED:
            is_current_school = method in _SAFE_READ_METHODS and path == "/api/v1/schools/current"
            is_logout = method in {"POST", "OPTIONS"} and path == "/api/v1/auth/logout"
            is_admin_billing = method in _SAFE_READ_METHODS and (
                path == "/api/v1/schools/admin/billing"
                or path.startswith("/api/v1/schools/admin/billing/")
            )
            if not (is_current_school or is_logout or is_admin_billing):
                return JsonResponse(
                    {
                        "code": "school_suspended",
                        "detail": (
                            "This school's account is temporarily suspended. "
                            "Please contact your school administrator or billing support."
                        ),
                    },
                    status=403,
                )

        elif status == School.BillingStatus.READ_ONLY:
            is_safe_read = method in _SAFE_READ_METHODS
            is_auth_route = path == "/api/v1/auth" or path.startswith("/api/v1/auth/")
            if not (is_safe_read or is_auth_route):
                return JsonResponse(
                    {
                        "code": "school_read_only",
                        "detail": (
                            "This school's account is in read-only mode. "
                            "Viewing and exports remain available while edits are disabled."
                        ),
                    },
                    status=403,
                )

        return self.get_response(request)
