from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import CsrfViewMiddleware

from common.errors import RuleViolation


def enforce_csrf(request: HttpRequest) -> None:
    middleware = CsrfViewMiddleware(lambda _req: HttpResponse())
    reason = middleware.process_view(request, lambda _req: HttpResponse(), (), {})
    if reason is not None:
        raise RuleViolation(
            "CSRF verification failed. Please refresh and try again.",
            code="csrf_failed",
            status_code=403,
        )
