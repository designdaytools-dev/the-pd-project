from uuid import UUID

from django.db.models import QuerySet
from django.http import HttpRequest

from apps.accounts.models import AccessCode
from apps.rbac.models import SchoolMember
from apps.rbac.selectors import get_active_member_for_user
from apps.schools.models import School
from common.errors import RuleViolation

SESSION_SCHOOL_ID_KEY = "auth_school_id"


def get_school_access_codes(*, school_id: UUID) -> QuerySet[AccessCode]:
    return (
        AccessCode.objects.select_related("school", "member", "member__role", "created_by")
        .filter(school_id=school_id)
        .order_by("-created_at")
    )


def resolve_session_member(request: HttpRequest) -> SchoolMember:
    """Enforce 4-layer tenant isolation: Host -> session school binding -> active SchoolMember."""
    school: School | None = getattr(request, "school", None)
    if school is None or not school.is_active:
        raise RuleViolation(
            "No active school is configured for this domain.",
            code="school_not_found",
            status_code=404,
        )
    user = request.user
    if not getattr(user, "is_authenticated", False):
        raise RuleViolation("Authentication required.", code="unauthenticated", status_code=401)

    session_school_id = request.session.get(SESSION_SCHOOL_ID_KEY)
    if session_school_id is not None and session_school_id != str(school.id):
        raise RuleViolation(
            "Your session belongs to a different school. Please sign in again.",
            code="tenant_mismatch",
            status_code=403,
        )

    member = get_active_member_for_user(school_id=school.id, user_id=user.id)
    if member is None:
        raise RuleViolation(
            "You do not have an active membership in this school.",
            code="forbidden",
            status_code=403,
        )
    return member
