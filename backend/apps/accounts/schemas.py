from datetime import datetime
from uuid import UUID

from ninja import Schema


class AccessCodeLoginIn(Schema):
    code: str


class AuthSchoolOut(Schema):
    id: UUID
    name: str
    slug: str
    engine_version: str
    timezone: str


class AuthMemberOut(Schema):
    id: UUID
    email: str
    full_name: str
    role_name: str
    role_slug: str
    data_scope: str
    division: str | None = None
    department: str | None = None


class AuthSessionOut(Schema):
    school: AuthSchoolOut
    member: AuthMemberOut
    module_permissions: dict[str, bool]
    csrf_token: str


class LogoutOut(Schema):
    ok: bool


class AccessCodeItemOut(Schema):
    id: UUID
    member_id: UUID
    member_name: str
    member_email: str
    code_prefix: str
    status: str
    expires_at: datetime
    used_at: datetime | None = None
    created_at: datetime


class AccessCodeListOut(Schema):
    codes: list[AccessCodeItemOut]


class AccessCodeGenerateIn(Schema):
    member_ids: list[UUID] | None = None
    ttl_hours: int = 24


class GeneratedAccessCodeOut(Schema):
    id: UUID
    member_id: UUID
    member_name: str
    member_email: str
    code: str
    expires_at: datetime


class AccessCodeGenerateOut(Schema):
    codes: list[GeneratedAccessCodeOut]
