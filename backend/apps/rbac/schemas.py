from typing import Any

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
