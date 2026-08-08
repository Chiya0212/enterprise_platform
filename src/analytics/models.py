"""Analytics domain: event pipeline, KPI snapshots, saved reports."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from src.core.models import TimeStampedModel


class EventQuerySet(models.QuerySet):
    def named(self, name: str):
        return self.filter(name=name)

    def since(self, days: int = 7):
        return self.filter(created_at__gte=timezone.now() - timezone.timedelta(days=days))


class Event(TimeStampedModel):
    """Append-only behavioural event; the raw layer of the analytics pipeline."""

    name = models.CharField(max_length=60, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="events",
    )
    tenant = models.ForeignKey(
        "saas.Tenant", null=True, blank=True, on_delete=models.SET_NULL, related_name="events"
    )
    payload = models.JSONField(default=dict, blank=True)

    objects = EventQuerySet.as_manager()

    class Meta(TimeStampedModel.Meta):
        indexes = [models.Index(fields=["name", "created_at"])]

    def __str__(self) -> str:
        return f"{self.name}@{self.created_at:%Y-%m-%d %H:%M}"

    @classmethod
    def log(cls, name: str, user=None, tenant=None, **payload) -> "Event":
        actor = user if getattr(user, "is_authenticated", False) else None
        return cls.objects.create(name=name, actor=actor, tenant=tenant, payload=payload)


class KPISnapshot(TimeStampedModel):
    """Pre-aggregated daily metrics powering fast dashboard reads."""

    captured_for = models.DateField(unique=True)
    revenue = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    orders = models.PositiveIntegerField(default=0)
    active_users = models.PositiveIntegerField(default=0)
    error_rate = models.FloatField(default=0.0)
    avg_response_ms = models.FloatField(default=0.0)

    class Meta(TimeStampedModel.Meta):
        ordering = ("-captured_for",)

    def __str__(self) -> str:
        return f"KPI {self.captured_for}"


class Report(TimeStampedModel):
    class Kind(models.TextChoices):
        REVENUE = "revenue", "Revenue"
        FUNNEL = "funnel", "Conversion funnel"
        RELIABILITY = "reliability", "Reliability"

    title = models.CharField(max_length=140)
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.REVENUE)
    definition = models.JSONField(default=dict, blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="reports")

    def __str__(self) -> str:
        return self.title
