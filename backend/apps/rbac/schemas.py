from typing import Any
from uuid import UUID

from ninja import Schema


class RosterWarningOut(Schema):
    row_number: int
    field: str
    code: str
    message: str


class RosterPreviewRowOut(Schema):
    row_number: int
    email: str
    full_name: str
    role: str
    division: str
    department: str
    supervisor_email: str
    is_active: bool
    extra_attributes: dict[str, str]
    will_skip: bool


class RosterImportPreviewOut(Schema):
    filename: str
    total_rows: int
    valid_rows: int
    skipped_rows: int
    headers: list[str]
    column_mapping: dict[str, str | None]
    extra_columns: list[str]
    existing_extra_columns: list[str]
    warnings: list[RosterWarningOut]
    sample_rows: list[RosterPreviewRowOut]


class RosterImportCommitOut(Schema):
    created: int
    updated: int
    skipped: int
    divisions_created: int
    departments_created: int
    supervisors_linked: int
    extra_columns: list[str]
    warnings: list[RosterWarningOut]


class RosterMembersOut(Schema):
    total: int
    page: int
    page_size: int
    columns: list[str]
    extra_columns: list[str]
    members: list[dict[str, Any]]


class RosterOptionOut(Schema):
    id: UUID
    name: str


class RosterSupervisorOptionOut(Schema):
    id: UUID
    full_name: str
    email: str


class RosterOptionsOut(Schema):
    roles: list[RosterOptionOut]
    divisions: list[RosterOptionOut]
    departments: list[RosterOptionOut]
    supervisors: list[RosterSupervisorOptionOut]


class RosterMemberCreateIn(Schema):
    email: str
    full_name: str = ""
    role_id: UUID
    division_id: UUID | None = None
    department_id: UUID | None = None
    supervisor_id: UUID | None = None
    is_active: bool = True


class RosterMemberUpdateIn(Schema):
    full_name: str | None = None
    role_id: UUID | None = None
    division_id: UUID | None = None
    department_id: UUID | None = None
    supervisor_id: UUID | None = None
    is_active: bool | None = None


class RosterMemberSingleOut(Schema):
    id: UUID
    email: str
    full_name: str
    role_id: UUID
    role: str
    division_id: UUID | None = None
    division: str
    department_id: UUID | None = None
    department: str
    supervisor_id: UUID | None = None
    supervisor_email: str
    is_active: bool


class RoleItemOut(Schema):
    id: UUID
    name: str
    slug: str
    description: str
    data_scope: str
    mask_teacher_names: bool
    is_system_default: bool
    member_count: int
    module_permissions: dict[str, bool]


class RolesListOut(Schema):
    school_feature_flags: dict[str, bool]
    roles: list[RoleItemOut]


class RoleWriteIn(Schema):
    name: str
    description: str = ""
    data_scope: str = "OWN"
    mask_teacher_names: bool = False
    module_permissions: dict[str, bool] = {}


class OkOut(Schema):
    ok: bool
