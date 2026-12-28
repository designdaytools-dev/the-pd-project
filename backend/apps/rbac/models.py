import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.schools.models import Department, Division, School

ALL_TABLES_KEY = "all"
ALLOWED_ROW_RULE_OPS = frozenset({"eq", "neq", "in", "not_in"})

DEFAULT_MODULE_PERMISSIONS: dict[str, bool] = {
    "insights": True,
    "takeaways": True,
    "support_feedback": True,
    "goals": False,
    "pd_log": False,
    "observations": False,
    "peer_feedback": False,
    "raw_responses": False,
    "edit_raw_responses": False,
    "export_csv": False,
    "admin_setup": False,
    "manage_roles": False,
    "manage_roster": False,
    "manage_access_codes": False,
    "import_surveys": False,
}


def default_module_permissions() -> dict[str, bool]:
    return dict(DEFAULT_MODULE_PERMISSIONS)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def normalize_dataset_key(value: str) -> str:
    cleaned = value.strip().lower()
    return cleaned or ALL_TABLES_KEY


class DataScope(models.TextChoices):
    OWN = "OWN", "Own Data Only"
    DEPARTMENT = "DEPARTMENT", "Department"
    DIVISION = "DIVISION", "Division"
    SCHOOL = "SCHOOL", "Entire School"


class Role(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="roles")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120)
    description = models.CharField(max_length=255, blank=True)
    data_scope = models.CharField(
        max_length=16,
        choices=DataScope.choices,
        default=DataScope.OWN,
    )
    module_permissions = models.JSONField(default=default_module_permissions, blank=True)
    mask_teacher_names = models.BooleanField(default=False)
    is_system_default = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["school", "slug"],
                name="unique_role_slug_per_school",
            )
        ]

    def __str__(self) -> str:
        return f"{self.school.name} — {self.name}"


class RoleColumnPolicy(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(
        School,
        on_delete=models.CASCADE,
        related_name="role_column_policies",
    )
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="column_policies")
    dataset_key = models.CharField(
        max_length=120,
        default=ALL_TABLES_KEY,
        help_text=(
            "Use 'all' for every table/dataset, or a specific table key "
            "(e.g. raw_responses, course_survey)."
        ),
    )
    hide_table = models.BooleanField(
        default=False,
        help_text="Hide this entire table/dataset from users with this role.",
    )
    hidden_columns = models.JSONField(
        default=list,
        blank=True,
        help_text="Column keys stripped server-side before returning JSON.",
    )
    hidden_row_rules = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Optional list of row-exclusion rules: "
            '[{"field": "id", "op": "in", "value": ["row-1"]}]. '
            "Allowed ops: eq, neq, in, not_in."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["dataset_key"]
        verbose_name = "Role Table & Column Policy"
        verbose_name_plural = "Role Table & Column Policies"
        constraints = [
            models.UniqueConstraint(
                fields=["role", "dataset_key"],
                name="unique_policy_per_role_dataset",
            )
        ]

    def clean(self) -> None:
        self.dataset_key = normalize_dataset_key(self.dataset_key)
        if self.role_id and not self.school_id:
            self.school_id = self.role.school_id
        if self.role_id and self.school_id and self.role.school_id != self.school_id:
            raise ValidationError({"role": "Role must belong to the same school."})
        if not isinstance(self.hidden_columns, list) or not all(
            isinstance(col, str) and col.strip() for col in self.hidden_columns
        ):
            raise ValidationError({"hidden_columns": "Must be a list of non-empty column keys."})
        if not isinstance(self.hidden_row_rules, list):
            raise ValidationError({"hidden_row_rules": "Must be a list of rule objects."})
        for rule in self.hidden_row_rules:
            if (
                not isinstance(rule, dict)
                or not isinstance(rule.get("field"), str)
                or not rule["field"].strip()
                or rule.get("op") not in ALLOWED_ROW_RULE_OPS
                or "value" not in rule
            ):
                raise ValidationError(
                    {
                        "hidden_row_rules": (
                            "Each rule must have non-empty 'field', 'op' in "
                            "(eq, neq, in, not_in), and 'value'."
                        )
                    }
                )

    def save(self, *args, **kwargs) -> None:
        self.dataset_key = normalize_dataset_key(self.dataset_key)
        if self.role_id and not self.school_id:
            self.school_id = self.role.school_id
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.role} [{self.dataset_key}]"


class SchoolMember(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="school_memberships",
    )
    email = models.EmailField(max_length=254)
    full_name = models.CharField(max_length=255, blank=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="members")
    division = models.ForeignKey(
        Division,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="members",
    )
    department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="members",
    )
    supervisor = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="direct_reports",
    )
    extra_attributes = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["school", "full_name", "email"]
        constraints = [
            models.UniqueConstraint(
                fields=["school", "email"],
                name="unique_member_email_per_school",
            )
        ]
        indexes = [
            models.Index(fields=["school", "is_active"]),
            models.Index(fields=["school", "role"]),
            models.Index(fields=["school", "department"]),
            models.Index(fields=["school", "division"]),
            models.Index(fields=["school", "supervisor"]),
        ]

    def clean(self) -> None:
        self.email = normalize_email(self.email)
        errors: dict[str, str] = {}
        if self.role_id and self.school_id and self.role.school_id != self.school_id:
            errors["role"] = "Role must belong to the same school."
        if self.division_id and self.school_id and self.division.school_id != self.school_id:
            errors["division"] = "Division must belong to the same school."
        if self.department_id and self.school_id and self.department.school_id != self.school_id:
            errors["department"] = "Department must belong to the same school."
        if self.supervisor_id:
            if self.id and self.supervisor_id == self.id:
                errors["supervisor"] = "A member cannot be their own supervisor."
            elif self.school_id and self.supervisor.school_id != self.school_id:
                errors["supervisor"] = "Supervisor must belong to the same school."
        if not isinstance(self.extra_attributes, dict):
            errors["extra_attributes"] = "Extra attributes must be a JSON object."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs) -> None:
        self.email = normalize_email(self.email)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        label = self.full_name or self.email
        return f"{label} ({self.school.name} — {self.role.name})"
