from datetime import date
from uuid import UUID

from ninja import Schema


class SchoolPortalOut(Schema):
    id: UUID
    name: str
    slug: str
    logo_url: str | None
    timezone: str
    engine_version: str
    sso_provider: str
    allow_access_code_login: bool


class OrgUnitOut(Schema):
    id: UUID
    name: str


class OrgUnitCreateIn(Schema):
    name: str


class AcademicTermOut(Schema):
    id: UUID
    name: str
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool


class AcademicTermCreateIn(Schema):
    name: str
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False


class AcademicTermUpdateIn(Schema):
    name: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool | None = None


class SchoolAdminSettingsOut(Schema):
    id: UUID
    name: str
    slug: str
    logo_url: str | None
    timezone: str
    sso_provider: str
    allow_access_code_login: bool
    allowed_email_domains: list[str]
    divisions: list[OrgUnitOut]
    departments: list[OrgUnitOut]
    terms: list[AcademicTermOut]


class SchoolAdminSettingsUpdateIn(Schema):
    timezone: str | None = None
    allow_access_code_login: bool | None = None
    allowed_email_domains: list[str] | None = None


class OkOut(Schema):
    ok: bool


class ErrorOut(Schema):
    code: str
    detail: str
