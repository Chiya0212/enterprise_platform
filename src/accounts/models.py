"""Identity: custom user, RBAC roles, API keys."""
import secrets

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from src.core.models import TimeStampedModel


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower()
        extra.setdefault("username", email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role=User.Role.ADMIN)
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    """Email-first user with a single coarse platform role."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrator"
        MANAGER = "manager", "Manager"
        ANALYST = "analyst", "Analyst"
        CUSTOMER = "customer", "Customer"

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.CUSTOMER)
    job_title = models.CharField(max_length=120, blank=True)
    mfa_enabled = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        ordering = ("email",)

    def __str__(self) -> str:
        return self.email

    @property
    def display_name(self) -> str:
        return self.get_full_name() or self.email.split("@")[0]

    def has_platform_role(self, *roles: str) -> bool:
        return self.is_superuser or self.role in roles


class APIKey(TimeStampedModel):
    """Server-to-server credential; only the prefix is ever displayed again."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="api_keys")
    label = models.CharField(max_length=80)
    prefix = models.CharField(max_length=12, unique=True)
    hashed_key = models.CharField(max_length=128)
    last_used_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.label} ({self.prefix})"

    @classmethod
    def issue(cls, user: User, label: str) -> tuple["APIKey", str]:
        from django.contrib.auth.hashers import make_password

        raw = secrets.token_urlsafe(32)
        prefix = raw[:8]
        instance = cls.objects.create(
            user=user, label=label, prefix=prefix, hashed_key=make_password(raw)
        )
        return instance, raw

    def verify(self, raw: str) -> bool:
        from django.contrib.auth.hashers import check_password

        return self.is_active and check_password(raw, self.hashed_key)
