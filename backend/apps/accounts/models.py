import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.rbac.models import SchoolMember
from apps.schools.models import School


class AccessCode(models.Model):
    """Single-use, time-limited backup login code for a specific SchoolMember."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="access_codes")
    member = models.ForeignKey(
        SchoolMember,
        on_delete=models.CASCADE,
        related_name="access_codes",
    )
    code_prefix = models.CharField(
        max_length=12,
        help_text="First 4 characters of the code for admin reference only.",
    )
    code_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_access_codes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["school", "used_at", "expires_at"]),
            models.Index(fields=["member", "created_at"]),
        ]

    @property
    def status(self) -> str:
        if self.used_at is not None:
            return "used"
        if self.expires_at <= timezone.now():
            return "expired"
        return "active"

    def clean(self) -> None:
        if self.member_id and not self.school_id:
            self.school_id = self.member.school_id
        if self.member_id and self.school_id and self.member.school_id != self.school_id:
            raise ValidationError({"member": "Member must belong to the same school."})

    def save(self, *args, **kwargs) -> None:
        if self.member_id and not self.school_id:
            self.school_id = self.member.school_id
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.code_prefix}**** — {self.member.email} ({self.status})"
