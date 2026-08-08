"""API gateway domain: service registry, routes, circuit breaker state."""
from django.db import models
from django.utils import timezone

from src.core.models import TimeStampedModel


class Service(TimeStampedModel):
    class Status(models.TextChoices):
        HEALTHY = "healthy", "Healthy"
        DEGRADED = "degraded", "Degraded"
        DOWN = "down", "Down"

    name = models.CharField(max_length=80, unique=True)
    base_url = models.URLField()
    owner_team = models.CharField(max_length=80, default="platform")
    version = models.CharField(max_length=20, default="v1")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.HEALTHY)
    last_checked_at = models.DateTimeField(null=True, blank=True)

    class Meta(TimeStampedModel.Meta):
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name}:{self.version}"


class Route(TimeStampedModel):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="routes")
    path_prefix = models.CharField(max_length=120)
    methods = models.CharField(max_length=60, default="GET,POST")
    requires_auth = models.BooleanField(default=True)
    rate_limit_per_minute = models.PositiveIntegerField(default=100)
    timeout_ms = models.PositiveIntegerField(default=3000)
    is_enabled = models.BooleanField(default=True)

    class Meta(TimeStampedModel.Meta):
        constraints = [
            models.UniqueConstraint(fields=["service", "path_prefix"], name="uniq_service_path")
        ]

    def __str__(self) -> str:
        return f"{self.path_prefix} -> {self.service.name}"

    def allows(self, method: str) -> bool:
        return method.upper() in {m.strip().upper() for m in self.methods.split(",")}


class UpstreamCall(TimeStampedModel):
    """Observability record for every proxied request."""

    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="calls")
    method = models.CharField(max_length=8)
    status_code = models.PositiveSmallIntegerField()
    latency_ms = models.FloatField()
    correlation_id = models.CharField(max_length=64, blank=True)

    class Meta(TimeStampedModel.Meta):
        indexes = [models.Index(fields=["status_code", "created_at"])]


class CircuitBreaker(TimeStampedModel):
    class State(models.TextChoices):
        CLOSED = "closed", "Closed"
        OPEN = "open", "Open"
        HALF_OPEN = "half_open", "Half open"

    service = models.OneToOneField(Service, on_delete=models.CASCADE, related_name="breaker")
    state = models.CharField(max_length=10, choices=State.choices, default=State.CLOSED)
    failure_count = models.PositiveIntegerField(default=0)
    failure_threshold = models.PositiveIntegerField(default=5)
    opened_at = models.DateTimeField(null=True, blank=True)
    cooldown_seconds = models.PositiveIntegerField(default=30)

    def record_failure(self) -> str:
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = self.State.OPEN
            self.opened_at = timezone.now()
        self.save(update_fields=["failure_count", "state", "opened_at", "updated_at"])
        return self.state

    def record_success(self) -> str:
        self.failure_count = 0
        self.state = self.State.CLOSED
        self.opened_at = None
        self.save(update_fields=["failure_count", "state", "opened_at", "updated_at"])
        return self.state

    def allows_traffic(self) -> bool:
        if self.state == self.State.CLOSED:
            return True
        if self.state == self.State.OPEN and self.opened_at:
            elapsed = (timezone.now() - self.opened_at).total_seconds()
            if elapsed >= self.cooldown_seconds:
                self.state = self.State.HALF_OPEN
                self.save(update_fields=["state", "updated_at"])
                return True
        return self.state == self.State.HALF_OPEN
