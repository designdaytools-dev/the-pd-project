import uuid

from django.db import models
from django.db.models import Q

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
