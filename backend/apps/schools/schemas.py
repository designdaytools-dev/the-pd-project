from datetime import date, datetime
from typing import Literal
from uuid import UUID

from ninja import Schema

BillingStatusLiteral = Literal["ACTIVE", "PAST_DUE", "READ_ONLY", "SUSPENDED"]
VisibleInvoiceStatusLiteral = Literal["SENT", "PAID", "OVERDUE", "VOID"]


class SchoolPortalOut(Schema):
    id: UUID
    name: str
    slug: str
    logo_url: str | None
    timezone: str
    engine_version: str
    sso_provider: str
    allow_access_code_login: bool
    billing_status: BillingStatusLiteral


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


class PlatformRemittanceOut(Schema):
    company_name: str
    logo_url: str | None
    billing_email: str
    support_email: str
    mailing_address: str
    payment_instructions: str
    invoice_footer_note: str


class InvoiceLineItemOut(Schema):
    description: str
    quantity: int
    unit_price_cents: int


class SchoolInvoiceOut(Schema):
    id: UUID
    invoice_number: str
    po_number: str
    title: str
    period_start: date | None = None
    period_end: date | None = None
    line_items: list[InvoiceLineItemOut]
    amount_cents: int
    currency: str
    issued_date: date
    due_date: date | None = None
    status: VisibleInvoiceStatusLiteral
    payment_method: str
    payment_reference: str
    paid_at: datetime | None = None


class SchoolBillingOverviewOut(Schema):
    school_id: UUID
    billing_status: BillingStatusLiteral
    plan_name: str
    subscription_ends_at: date | None = None
    billing_contact_email: str
    balance_due_cents: int
    currency: str
    remittance: PlatformRemittanceOut
    invoices: list[SchoolInvoiceOut]
