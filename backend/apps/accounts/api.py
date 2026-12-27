from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import CsrfViewMiddleware, get_token
from django.shortcuts import redirect
from ninja import Router
from ninja.security import django_auth

from apps.accounts.schemas import AccessCodeLoginIn, AuthSessionOut, LogoutOut
from apps.accounts.selectors import resolve_session_member
from apps.accounts.services import (
    build_google_auth_url,
    complete_google_oauth,
    logout_session,
    redeem_access_code,
)
from apps.rbac.models import DEFAULT_MODULE_PERMISSIONS, SchoolMember
from apps.schools.models import DEFAULT_FEATURE_FLAGS
from apps.schools.schemas import ErrorOut
from common.errors import RuleViolation

router = Router(tags=["auth"])


def _enforce_csrf(request: HttpRequest) -> None:
    middleware = CsrfViewMiddleware(lambda _req: HttpResponse())
    reason = middleware.process_view(request, lambda _req: HttpResponse(), (), {})
    if reason is not None:
        raise RuleViolation(
            "CSRF verification failed. Please refresh and try again.",
            code="csrf_failed",
            status_code=403,
        )


def _effective_module_permissions(member: SchoolMember) -> dict[str, bool]:
    role_perms = member.role.module_permissions or {}
    school_flags = member.school.feature_flags or {}
    effective: dict[str, bool] = {}
    for key in DEFAULT_MODULE_PERMISSIONS:
        allowed = bool(role_perms.get(key, False))
        if allowed and key in DEFAULT_FEATURE_FLAGS:
            allowed = bool(school_flags.get(key, DEFAULT_FEATURE_FLAGS[key]))
        effective[key] = allowed
    return effective


def _serialize_session(request: HttpRequest, member: SchoolMember) -> dict[str, object]:
    csrf_token = get_token(request)
    return {
        "school": {
            "id": member.school.id,
            "name": member.school.name,
            "slug": member.school.slug,
            "engine_version": member.school.engine_version,
            "timezone": member.school.timezone,
        },
        "member": {
            "id": member.id,
            "email": member.email,
            "full_name": member.full_name,
            "role_name": member.role.name,
            "role_slug": member.role.slug,
            "data_scope": member.role.data_scope,
            "division": member.division.name if member.division else None,
            "department": member.department.name if member.department else None,
        },
        "module_permissions": _effective_module_permissions(member),
        "csrf_token": csrf_token,
    }


def _login_error_redirect(code: str) -> HttpResponse:
    return redirect(f"/login?{urlencode({'error': code})}")


@router.get("/google/start", auth=None)
def google_sso_start(request: HttpRequest) -> HttpResponse:
    try:
        auth_url = build_google_auth_url(request=request)
    except RuleViolation as exc:
        return _login_error_redirect(exc.code)
    return redirect(auth_url)


@router.get("/google/callback", auth=None)
def google_sso_callback(
    request: HttpRequest,
    code: str = "",
    state: str = "",
    error: str = "",
) -> HttpResponse:
    if error:
        return _login_error_redirect("oauth_cancelled")
    if not code or not state:
        return _login_error_redirect("invalid_oauth_state")
    try:
        complete_google_oauth(request=request, code=code, state=state)
    except RuleViolation as exc:
        return _login_error_redirect(exc.code)
    return redirect(settings.AUTH_POST_LOGIN_REDIRECT_PATH)


@router.post(
    "/access-code",
    response={200: AuthSessionOut, 401: ErrorOut, 403: ErrorOut, 404: ErrorOut, 429: ErrorOut},
    auth=None,
)
def access_code_login(request: HttpRequest, payload: AccessCodeLoginIn):
    _enforce_csrf(request)
    member = redeem_access_code(request=request, raw_code=payload.code)
    return 200, _serialize_session(request, member)


@router.get(
    "/me",
    response={200: AuthSessionOut, 401: ErrorOut, 403: ErrorOut, 404: ErrorOut},
    auth=None,
)
def get_current_session(request: HttpRequest):
    member = resolve_session_member(request)
    return 200, _serialize_session(request, member)


@router.post("/logout", response={200: LogoutOut}, auth=django_auth)
def logout_current_session(request: HttpRequest):
    logout_session(request)
    return 200, {"ok": True}
