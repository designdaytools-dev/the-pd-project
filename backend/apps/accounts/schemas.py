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
