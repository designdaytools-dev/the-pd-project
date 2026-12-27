from django.http import HttpRequest
from django.middleware.csrf import get_token
from ninja import Router

from apps.schools.models import School
from apps.schools.schemas import ErrorOut, SchoolPortalOut

router = Router(tags=["schools"])


@router.get("/current", response={200: SchoolPortalOut, 404: ErrorOut}, auth=None)
def get_current_school(request: HttpRequest):
    school: School | None = getattr(request, "school", None)
    if school is None:
        return 404, {
            "code": "school_not_found",
            "detail": "No active school is configured for this domain.",
        }

    get_token(request)
    logo_url = request.build_absolute_uri(school.logo.url) if school.logo else None
    return 200, {
        "id": school.id,
        "name": school.name,
        "slug": school.slug,
        "logo_url": logo_url,
        "timezone": school.timezone,
        "engine_version": school.engine_version,
        "sso_provider": school.sso_provider,
        "allow_access_code_login": school.allow_access_code_login,
    }
