import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

DEFAULT_FEATURE_FLAGS: dict[str, bool] = {
    "insights": True,
    "takeaways": True,
    "support_feedback": True,
    "goals": False,
    "pd_log": False,
    "observations": False,
    "peer_feedback": False,
    "ai_enabled": False,
    "growth_quadrant": False,
    "deidentified_mode": False,
    "manage_roster": True,
    "manage_access_codes": True,
    "manage_roles": True,
    "import_surveys": False,
    "admin_setup": True,
}


def default_feature_flags() -> dict[str, bool]:
    return dict(DEFAULT_FEATURE_FLAGS)


def normalize_domain_value(host: str) -> str:
    cleaned = host.strip().lower()
    if ":" in cleaned:
        cleaned = cleaned.split(":", 1)[0]
    return cleaned.rstrip(".")


class School(models.Model):
    class EngineVersion(models.TextChoices):
        V1 = "v1", "Engine v1 (Stable)"
        V2 = "v2", "Engine v2 (Next-Gen)"

    class SsoProvider(models.TextChoices):
        GOOGLE = "google", "Google Workspace SSO"
        MICROSOFT = "microsoft", "Microsoft 365 SSO"
        ACCESS_CODE_ONLY = "access_code_only", "Access Code Only"

    class OnboardingStatus(models.TextChoices):
        SETUP = "setup", "Initial Setup"
        ROSTER_IMPORTED = "roster_imported", "Roster Imported"
        DATASETS_LOADED = "datasets_loaded", "Datasets Loaded"
        LIVE = "live", "Live"

    class BillingStatus(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        PAST_DUE = "PAST_DUE", "Past Due"
        READ_ONLY = "READ_ONLY", "Read-Only"
        SUSPENDED = "SUSPENDED", "Suspended"

    class BillingAutomationMode(models.TextChoices):
        INHERIT = "INHERIT", "Inherit Platform Setting"
        AUTOMATED = "AUTOMATED", "Automated"
        MANUAL = "MANUAL", "Manual Only"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100, unique=True)
    logo = models.ImageField(upload_to="schools/logos/", blank=True)
    timezone = models.CharField(max_length=64, default="America/Los_Angeles")
    is_active = models.BooleanField(default=True)
    onboarding_status = models.CharField(
        max_length=32,
        choices=OnboardingStatus.choices,
        default=OnboardingStatus.SETUP,
    )
    engine_version = models.CharField(
        max_length=16,
        choices=EngineVersion.choices,
        default=EngineVersion.V1,
    )
    feature_flags = models.JSONField(default=default_feature_flags, blank=True)
    sso_provider = models.CharField(
        max_length=32,
        choices=SsoProvider.choices,
        default=SsoProvider.GOOGLE,
    )
    allowed_email_domains = models.JSONField(default=list, blank=True)
    allow_access_code_login = models.BooleanField(default=True)
    billing_status = models.CharField(
        max_length=16,
        choices=BillingStatus.choices,
        default=BillingStatus.ACTIVE,
        db_index=True,
    )
    billing_automation_mode = models.CharField(
        max_length=16,
        choices=BillingAutomationMode.choices,
        default=BillingAutomationMode.INHERIT,
    )
    plan_name = models.CharField(max_length=120, default="Annual School License")
    annual_price_cents = models.BigIntegerField(default=0)
    subscription_ends_at = models.DateField(null=True, blank=True)
    billing_contact_email = models.EmailField(blank=True, default="")
    billing_note = models.TextField(blank=True, default="")
    extra_config = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class SchoolDomain(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="domains")
    domain = models.CharField(max_length=255, unique=True)
    is_primary = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_primary", "domain"]
        constraints = [
            models.UniqueConstraint(
                fields=["school"],
                condition=Q(is_primary=True),
                name="unique_primary_domain_per_school",
            )
        ]

    def clean(self) -> None:
        self.domain = normalize_domain_value(self.domain)

    def save(self, *args, **kwargs) -> None:
        self.domain = normalize_domain_value(self.domain)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.domain


class Division(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="divisions")
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    extra_metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="unique_division_per_school")
        ]

    def __str__(self) -> str:
        return f"{self.school.name} — {self.name}"


class Department(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="departments")
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    extra_metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="unique_department_per_school")
        ]

    def __str__(self) -> str:
        return f"{self.school.name} — {self.name}"


class AcademicTerm(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="terms")
    name = models.CharField(max_length=120)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    extra_metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_current", "-start_date", "name"]
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="unique_term_per_school")
        ]

    def __str__(self) -> str:
        return f"{self.school.name} — {self.name}"


class PlatformBillingProfile(models.Model):
    """Singleton platform-wide issuer & remittance profile editable in Unfold Admin."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    company_name = models.CharField(max_length=200, default="PD Project Inc.")
    logo = models.ImageField(upload_to="billing/logos/", blank=True)
    billing_email = models.EmailField(blank=True, default="")
    support_email = models.EmailField(blank=True, default="")
    mailing_address = models.TextField(blank=True, default="")
    payment_instructions = models.TextField(blank=True, default="")
    invoice_footer_note = models.TextField(blank=True, default="")
    billing_automation_enabled = models.BooleanField(default=False)
    default_payment_terms_days = models.PositiveSmallIntegerField(default=30)
    renewal_invoice_lead_days = models.PositiveSmallIntegerField(default=30)
    read_only_grace_days = models.PositiveSmallIntegerField(default=0)
    suspend_grace_days = models.PositiveSmallIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Platform Billing Profile"
        verbose_name_plural = "Platform Billing Profile"

    def save(self, *args, **kwargs) -> None:
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "PlatformBillingProfile":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self) -> str:
        return self.company_name


class SchoolInvoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SENT = "SENT", "Sent"
        PAID = "PAID", "Paid"
        OVERDUE = "OVERDUE", "Overdue"
        VOID = "VOID", "Void"

    class PaymentMethod(models.TextChoices):
        CHECK = "CHECK", "Check"
        ACH = "ACH", "ACH"
        WIRE = "WIRE", "Wire Transfer"
        PO = "PO", "Purchase Order"
        OTHER = "OTHER", "Other"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="invoices")
    invoice_number = models.CharField(max_length=32, unique=True, blank=True)
    po_number = models.CharField(max_length=64, blank=True, default="")
    title = models.CharField(max_length=255)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    line_items = models.JSONField(default=list, blank=True)
    amount_cents = models.BigIntegerField(default=0)
    currency = models.CharField(max_length=8, default="USD")
    issued_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    payment_method = models.CharField(
        max_length=16,
        choices=PaymentMethod.choices,
        blank=True,
        default="",
    )
    payment_reference = models.CharField(max_length=128, blank=True, default="")
    paid_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issued_date", "-created_at"]
        indexes = [
            models.Index(fields=["school", "status", "-issued_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.invoice_number or 'DRAFT'} — {self.school.name}"


class BillingAuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name="billing_audit_logs",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="billing_audit_logs",
    )
    action = models.CharField(max_length=64)
    old_status = models.CharField(max_length=16, blank=True, default="")
    new_status = models.CharField(max_length=16, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    invoice = models.ForeignKey(
        SchoolInvoice,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["school", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.school.name} — {self.action} ({self.created_at:%Y-%m-%d})"
