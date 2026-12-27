import hashlib
import hmac
import http.client
import json
import secrets
import string
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from django.conf import settings
from django.contrib.auth import get_user_model, login, logout
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.http import HttpRequest
from django.utils import timezone

from apps.accounts.models import AccessCode
from apps.accounts.selectors import SESSION_SCHOOL_ID_KEY
from apps.rbac.models import SchoolMember, normalize_email
from apps.rbac.selectors import get_active_member_by_email
from apps.schools.models import School
from common.errors import RuleViolation

User = get_user_model()

ACCESS_CODE_ALPHABET = "".join(
    ch for ch in (string.ascii_uppercase + string.digits) if ch not in "01IO"
)
ACCESS_CODE_LENGTH = 8
ACCESS_CODE_TTL_HOURS = 24
ACCESS_CODE_RATE_LIMIT_MAX = 5
ACCESS_CODE_RATE_LIMIT_WINDOW_SECONDS = 900
ACCESS_CODE_RATE_LIMIT_PREFIX = "auth:access_code:attempts:"

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_OAUTH_HOST = "oauth2.googleapis.com"
GOOGLE_OAUTH_EXCHANGE_PATH = "/token"
GOOGLE_USERINFO_HOST = "openidconnect.googleapis.com"
GOOGLE_USERINFO_PATH = "/v1/userinfo"
GOOGLE_STATE_CACHE_PREFIX = "auth:google:state:"
GOOGLE_STATE_SESSION_KEY = "google_oauth_state"
GOOGLE_STATE_TTL_SECONDS = 600
GOOGLE_HTTP_TIMEOUT_SECONDS = 10
AUTH_BACKEND = "django.contrib.auth.backends.ModelBackend"


@dataclass(frozen=True)
class GeneratedAccessCode:
    access_code: AccessCode
    raw_code: str


def normalize_access_code(raw_code: str) -> str:
    return "".join(ch for ch in raw_code.strip().upper() if ch.isalnum())


def format_access_code(normalized: str) -> str:
    if len(normalized) == ACCESS_CODE_LENGTH:
        return f"{normalized[:4]}-{normalized[4:]}"
    return normalized


def hash_access_code(*, school_id: UUID, raw_code: str) -> str:
    normalized = normalize_access_code(raw_code)
    payload = f"{school_id}:{normalized}".encode()
    key = settings.SECRET_KEY.encode("utf-8")
    return hmac.new(key, payload, hashlib.sha256).hexdigest()


def _client_ip(request: HttpRequest) -> str:
    # Never trust X-Forwarded-For directly; REMOTE_ADDR is set by the trusted proxy/server.
    return str(request.META.get("REMOTE_ADDR") or "unknown")


def _rate_limit_key(school_id: UUID, client_ip: str) -> str:
    return f"{ACCESS_CODE_RATE_LIMIT_PREFIX}{school_id}:{client_ip}"


def _ensure_member_user(member: SchoolMember, *, display_name: str = "") -> Any:
    if member.user_id:
        return member.user
    with transaction.atomic():
        locked = (
            SchoolMember.objects.select_for_update(of=("self",))
            .select_related("user")
            .get(pk=member.pk)
        )
        if locked.user_id:
            member.user = locked.user
            return locked.user

        user = User.objects.filter(email__iexact=locked.email).first()
        if user is None:
            username = f"u_{uuid.uuid4().hex[:20]}"
            user = User(username=username, email=locked.email, is_active=True)
            user.set_unusable_password()
            user.save()

        locked.user = user
        update_fields = ["user"]
        if not locked.full_name and display_name.strip():
            locked.full_name = display_name.strip()[:255]
            update_fields.append("full_name")
        locked.save(update_fields=update_fields)
        member.user = user
        member.full_name = locked.full_name
        return user


def _establish_school_session(request: HttpRequest, *, member: SchoolMember, user: Any) -> None:
    login(request, user, backend=AUTH_BACKEND)
    request.session[SESSION_SCHOOL_ID_KEY] = str(member.school_id)


def logout_session(request: HttpRequest) -> None:
    request.session.pop(SESSION_SCHOOL_ID_KEY, None)
    request.session.pop(GOOGLE_STATE_SESSION_KEY, None)
    logout(request)


def generate_access_code(
    *,
    member: SchoolMember,
    created_by: Any = None,
    ttl_hours: int = ACCESS_CODE_TTL_HOURS,
) -> GeneratedAccessCode:
    if not member.is_active or not member.school.is_active:
        raise RuleViolation(
            "Access codes can only be generated for active members of an active school.",
            code="member_inactive",
            status_code=400,
        )
    expires_at = timezone.now() + timedelta(hours=ttl_hours)
    for _ in range(5):
        raw_chars = "".join(secrets.choice(ACCESS_CODE_ALPHABET) for _ in range(ACCESS_CODE_LENGTH))
        formatted = format_access_code(raw_chars)
        code_hash = hash_access_code(school_id=member.school_id, raw_code=raw_chars)
        try:
            code_obj = AccessCode.objects.create(
                school=member.school,
                member=member,
                code_prefix=raw_chars[:4],
                code_hash=code_hash,
                expires_at=expires_at,
                created_by=created_by if getattr(created_by, "is_authenticated", False) else None,
            )
            return GeneratedAccessCode(access_code=code_obj, raw_code=formatted)
        except IntegrityError:
            continue
    raise RuleViolation("Unable to generate a unique access code. Please retry.", status_code=500)


def generate_bulk_access_codes(
    *,
    school: School,
    members: Iterable[SchoolMember],
    created_by: Any = None,
    ttl_hours: int = ACCESS_CODE_TTL_HOURS,
) -> list[GeneratedAccessCode]:
    if not school.is_active:
        raise RuleViolation("School is not active.", code="school_inactive", status_code=400)
    results: list[GeneratedAccessCode] = []
    with transaction.atomic():
        for member in members:
            if member.school_id != school.id:
                raise RuleViolation(
                    "All members must belong to the selected school.",
                    code="tenant_mismatch",
                    status_code=403,
                )
            if not member.is_active:
                continue
            results.append(
                generate_access_code(member=member, created_by=created_by, ttl_hours=ttl_hours)
            )
    return results


def redeem_access_code(*, request: HttpRequest, raw_code: str) -> SchoolMember:
    school: School | None = getattr(request, "school", None)
    if school is None or not school.is_active:
        raise RuleViolation(
            "No active school is configured for this domain.",
            code="school_not_found",
            status_code=404,
        )
    if not school.allow_access_code_login:
        raise RuleViolation(
            "Access code sign-in is disabled for this school.",
            code="access_code_disabled",
            status_code=403,
        )

    rate_key = _rate_limit_key(school.id, _client_ip(request))
    attempts = int(cache.get(rate_key, 0) or 0)
    if attempts >= ACCESS_CODE_RATE_LIMIT_MAX:
        raise RuleViolation(
            "Too many failed access code attempts. Please wait 15 minutes and try again.",
            code="rate_limited",
            status_code=429,
        )

    normalized = normalize_access_code(raw_code)
    if not normalized:
        cache.set(rate_key, attempts + 1, timeout=ACCESS_CODE_RATE_LIMIT_WINDOW_SECONDS)
        raise RuleViolation(
            "Invalid or expired access code.", code="invalid_access_code", status_code=401
        )

    code_hash = hash_access_code(school_id=school.id, raw_code=normalized)
    now = timezone.now()

    with transaction.atomic():
        access_code = (
            AccessCode.objects.select_for_update(of=("self",))
            .select_related(
                "member",
                "member__school",
                "member__role",
                "member__division",
                "member__department",
                "member__user",
            )
            .filter(school_id=school.id, code_hash=code_hash)
            .first()
        )
        if (
            access_code is None
            or not hmac.compare_digest(access_code.code_hash, code_hash)
            or access_code.used_at is not None
            or access_code.expires_at <= now
            or not access_code.member.is_active
        ):
            cache.set(rate_key, attempts + 1, timeout=ACCESS_CODE_RATE_LIMIT_WINDOW_SECONDS)
            raise RuleViolation(
                "Invalid or expired access code.",
                code="invalid_access_code",
                status_code=401,
            )

        access_code.used_at = now
        access_code.save(update_fields=["used_at"])
        member = access_code.member

    cache.delete(rate_key)
    user = _ensure_member_user(member)
    _establish_school_session(request, member=member, user=user)
    return member


def _get_google_redirect_uri(request: HttpRequest) -> str:
    configured = getattr(settings, "GOOGLE_OAUTH_REDIRECT_URI", "").strip()
    if configured:
        return configured
    return request.build_absolute_uri("/api/v1/auth/google/callback")


def build_google_auth_url(*, request: HttpRequest) -> str:
    school: School | None = getattr(request, "school", None)
    if school is None or not school.is_active:
        raise RuleViolation(
            "No active school is configured for this domain.",
            code="school_not_found",
            status_code=404,
        )
    if school.sso_provider != School.SsoProvider.GOOGLE:
        raise RuleViolation(
            "Google Workspace SSO is not enabled for this school.",
            code="sso_not_enabled",
            status_code=403,
        )
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "").strip()
    client_secret = getattr(settings, "GOOGLE_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise RuleViolation(
            "Google Workspace SSO is not configured on this server.",
            code="sso_not_configured",
            status_code=503,
        )

    state = secrets.token_urlsafe(32)
    redirect_uri = _get_google_redirect_uri(request)
    cache.set(
        f"{GOOGLE_STATE_CACHE_PREFIX}{state}",
        {"school_id": str(school.id), "redirect_uri": redirect_uri},
        timeout=GOOGLE_STATE_TTL_SECONDS,
    )
    request.session[GOOGLE_STATE_SESSION_KEY] = state

    params: dict[str, str] = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    allowed_domains = [
        d.strip().lower()
        for d in (school.allowed_email_domains or [])
        if isinstance(d, str) and d.strip()
    ]
    if len(allowed_domains) == 1:
        params["hd"] = allowed_domains[0]
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def _https_json_request(
    *,
    host: str,
    path: str,
    method: str,
    headers: dict[str, str],
    body: bytes | None = None,
) -> dict[str, Any]:
    conn = http.client.HTTPSConnection(host, timeout=GOOGLE_HTTP_TIMEOUT_SECONDS)
    try:
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        if resp.status >= 400:
            raise OSError(f"HTTP {resp.status}")
        return dict(json.loads(raw))
    finally:
        conn.close()


def _exchange_google_code(*, code: str, redirect_uri: str) -> dict[str, Any]:
    body = urlencode(
        {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")
    try:
        return _https_json_request(
            host=GOOGLE_OAUTH_HOST,
            path=GOOGLE_OAUTH_EXCHANGE_PATH,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            body=body,
        )
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
        raise RuleViolation(
            "Could not verify your Google sign-in. Please try again.",
            code="oauth_exchange_failed",
            status_code=400,
        ) from exc


def _fetch_google_userinfo(*, access_token: str) -> dict[str, Any]:
    try:
        return _https_json_request(
            host=GOOGLE_USERINFO_HOST,
            path=GOOGLE_USERINFO_PATH,
            method="GET",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
        raise RuleViolation(
            "Could not load your Google profile. Please try again.",
            code="oauth_userinfo_failed",
            status_code=400,
        ) from exc


def complete_google_oauth(*, request: HttpRequest, code: str, state: str) -> SchoolMember:
    school: School | None = getattr(request, "school", None)
    if school is None or not school.is_active:
        raise RuleViolation(
            "No active school is configured for this domain.",
            code="school_not_found",
            status_code=404,
        )
    if school.sso_provider != School.SsoProvider.GOOGLE:
        raise RuleViolation(
            "Google Workspace SSO is not enabled for this school.",
            code="sso_not_enabled",
            status_code=403,
        )

    session_state = str(request.session.pop(GOOGLE_STATE_SESSION_KEY, "") or "")
    cache_key = f"{GOOGLE_STATE_CACHE_PREFIX}{state}"
    cached = cache.get(cache_key)
    cache.delete(cache_key)

    if (
        not state
        or not session_state
        or not secrets.compare_digest(session_state, state)
        or not isinstance(cached, dict)
        or cached.get("school_id") != str(school.id)
    ):
        raise RuleViolation(
            "Your sign-in session expired or did not match this school. Please try again.",
            code="invalid_oauth_state",
            status_code=400,
        )

    redirect_uri = str(cached.get("redirect_uri") or _get_google_redirect_uri(request))
    token_data = _exchange_google_code(code=code, redirect_uri=redirect_uri)
    access_token = str(token_data.get("access_token") or "")
    if not access_token:
        raise RuleViolation(
            "Google did not return an access token.",
            code="oauth_exchange_failed",
            status_code=400,
        )

    userinfo = _fetch_google_userinfo(access_token=access_token)
    if userinfo.get("email_verified") is not True:
        raise RuleViolation(
            "Your Google email address must be verified before signing in.",
            code="email_not_verified",
            status_code=403,
        )

    email = normalize_email(str(userinfo.get("email") or ""))
    if "@" not in email:
        raise RuleViolation(
            "Google did not return a valid email address.",
            code="invalid_email",
            status_code=403,
        )

    email_domain = email.rsplit("@", 1)[1]
    hd_domain = str(userinfo.get("hd") or "").strip().lower()
    allowed_domains = {
        d.strip().lower()
        for d in (school.allowed_email_domains or [])
        if isinstance(d, str) and d.strip()
    }
    if allowed_domains and (
        email_domain not in allowed_domains or hd_domain not in allowed_domains
    ):
        raise RuleViolation(
            "Your Google Workspace domain is not authorized for this school.",
            code="domain_not_allowed",
            status_code=403,
        )

    member = get_active_member_by_email(school_id=school.id, email=email)
    if member is None:
        raise RuleViolation(
            "No active staff membership was found for this email in this school.",
            code="member_not_found",
            status_code=403,
        )

    user = _ensure_member_user(member, display_name=str(userinfo.get("name") or ""))
    _establish_school_session(request, member=member, user=user)
    return member
