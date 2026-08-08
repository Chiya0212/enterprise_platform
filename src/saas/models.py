"""Multi-tenant SaaS domain: tenants, plans, subscriptions, seats, usage."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from src.core.models import TimeStampedModel


class Plan(TimeStampedModel):
    class Tier(models.TextChoices):
        FREE = "free", "Free"
        STARTER = "starter", "Starter"
        GROWTH = "growth", "Growth"
        ENTERPRISE = "enterprise", "Enterprise"

    name = models.CharField(max_length=60, unique=True)
    tier = models.CharField(max_length=12, choices=Tier.choices, default=Tier.STARTER)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    seat_limit = models.PositiveIntegerField(default=5)
    api_quota_per_day = models.PositiveIntegerField(default=10_000)
    features = models.JSONField(default=list, blank=True)

    class Meta(TimeStampedModel.Meta):
        ordering = ("monthly_price",)

    def __str__(self) -> str:
        return f"{self.name} ({self.tier})"


class Tenant(TimeStampedModel):
    """Logical isolation boundary; every tenant row is scoped by FK."""

    name = models.CharField(max_length=140, unique=True)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name="owned_tenants")
    region = models.CharField(max_length=32, default="us-east-1")
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name

    @property
    def seats_used(self) -> int:
        return self.memberships.count()

    @property
    def current_subscription(self):
        return self.subscriptions.filter(status=Subscription.Status.ACTIVE).first()


class Membership(TimeStampedModel):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        ADMIN = "admin", "Admin"
        MEMBER = "member", "Member"
        VIEWER = "viewer", "Viewer"

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="memberships")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)

    class Meta(TimeStampedModel.Meta):
        constraints = [models.UniqueConstraint(fields=["tenant", "user"], name="uniq_tenant_user")]

    def __str__(self) -> str:
        return f"{self.user_id}@{self.tenant_id}:{self.role}"


class SubscriptionQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=Subscription.Status.ACTIVE)

    def monthly_recurring_revenue(self) -> Decimal:
        total = self.active().aggregate(v=models.Sum("plan__monthly_price"))["v"]
        return total or Decimal("0.00")


class Subscription(TimeStampedModel):
    class Status(models.TextChoices):
        TRIALING = "trialing", "Trialing"
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past due"
        CANCELLED = "cancelled", "Cancelled"

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.TRIALING)
    started_at = models.DateTimeField(default=timezone.now)
    renews_at = models.DateTimeField(null=True, blank=True)

    objects = SubscriptionQuerySet.as_manager()

    def __str__(self) -> str:
        return f"{self.tenant.slug}:{self.plan.name}:{self.status}"


class UsageRecord(TimeStampedModel):
    """Daily metered usage per tenant, used for quota enforcement and billing."""

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="usage")
    day = models.DateField(default=timezone.localdate)
    api_calls = models.PositiveIntegerField(default=0)
    storage_mb = models.PositiveIntegerField(default=0)

    class Meta(TimeStampedModel.Meta):
        constraints = [models.UniqueConstraint(fields=["tenant", "day"], name="uniq_tenant_day")]
