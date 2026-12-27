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


class ErrorOut(Schema):
    code: str
    detail: str
