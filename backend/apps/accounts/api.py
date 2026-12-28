from urllib.parse import urlencode
from uuid import UUID

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.utils import timezone
from ninja import Router
from ninja.security import django_auth

from apps.accounts.models import AccessCode
from apps.accounts.schemas import (
    AccessCodeGenerateIn,
    AccessCodeGenerateOut,
    AccessCodeListOut,
    AccessCodeLoginIn,
    AuthSessionOut,
    LogoutOut,
)
from apps.accounts.selectors import resolve_session_member
from apps.accounts.services import (
    build_google_auth_url,
    complete_google_oauth,
    generate_bulk_access_codes,
    logout_session,
    redeem_access_code,
)
from apps.rbac.models import DEFAULT_MODULE_PERMISSIONS, SchoolMember
from apps.rbac.permissions import has_module_access
from apps.schools.models import DEFAULT_FEATURE_FLAGS
from apps.schools.schemas import ErrorOut
from common.csrf import enforce_csrf
from common.errors import RuleViolation

router = Router(tags=["auth"])
access_codes_router = Router(tags=["access-codes"], auth=django_auth)


def _enforce_csrf(request: HttpRequest) -> None:
    enforce_csrf(request)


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


@access_codes_router.get("", response=AccessCodeListOut)
def list_access_codes(request: HttpRequest):
    member = resolve_session_member(request)
    if not has_module_access(member, "manage_access_codes"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    now = timezone.now()
    qs = (
        AccessCode.objects.filter(school_id=member.school_id)
        .select_related("member")
        .order_by("-created_at")[:100]
    )
    items = []
    for code in qs:
        if code.used_at is not None:
            status = "used"
        elif code.expires_at <= now:
            status = "expired"
        else:
            status = "active"
        items.append(
            {
                "id": code.id,
                "member_id": code.member_id,
                "member_name": code.member.full_name,
                "member_email": code.member.email,
                "code_prefix": code.code_prefix,
                "status": status,
                "expires_at": code.expires_at,
                "used_at": code.used_at,
                "created_at": code.created_at,
            }
        )
    return {"codes": items}


@access_codes_router.post("/generate", response=AccessCodeGenerateOut)
def generate_access_codes_endpoint(request: HttpRequest, payload: AccessCodeGenerateIn):
    _enforce_csrf(request)
    member = resolve_session_member(request)
    if not has_module_access(member, "manage_access_codes"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    safe_ttl = max(1, min(payload.ttl_hours, 168))
    qs = SchoolMember.objects.filter(school_id=member.school_id, is_active=True)
    if payload.member_ids:
        qs = qs.filter(id__in=payload.member_ids)
    targets = list(qs.order_by("full_name", "email"))
    if not targets:
        raise RuleViolation("No active staff members matched the selection.", status_code=400)
    generated = generate_bulk_access_codes(
        school=member.school,
        members=targets,
        created_by=request.user,
        ttl_hours=safe_ttl,
    )
    return {
        "codes": [
            {
                "id": item.access_code.id,
                "member_id": item.access_code.member_id,
                "member_name": item.access_code.member.full_name,
                "member_email": item.access_code.member.email,
                "code": item.raw_code,
                "expires_at": item.access_code.expires_at,
            }
            for item in generated
        ]
    }


@access_codes_router.delete("/{code_id}", response=LogoutOut)
def revoke_access_code_endpoint(request: HttpRequest, code_id: UUID):
    _enforce_csrf(request)
    member = resolve_session_member(request)
    if not has_module_access(member, "manage_access_codes"):
        raise RuleViolation("Permission denied.", code="forbidden", status_code=403)
    code = AccessCode.objects.filter(school_id=member.school_id, id=code_id).first()
    if code is None:
        raise RuleViolation("Access code not found.", code="not_found", status_code=404)
    if code.used_at is None and code.expires_at > timezone.now():
        code.expires_at = timezone.now()
        code.save(update_fields=["expires_at"])
    return {"ok": True}
