"""Tenant lifecycle and quota enforcement."""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from .models import Membership, Plan, Subscription, Tenant, UsageRecord


class SeatLimitExceeded(Exception):
    """Raised when a tenant tries to add more members than the plan allows."""


class QuotaExceeded(Exception):
    """Raised when metered API usage passes the plan quota."""


class TenantService:
    @transaction.atomic
    def provision(self, owner, name: str, plan: Plan | None = None) -> Tenant:
        tenant = Tenant.objects.create(owner=owner, name=name)
        Membership.objects.create(tenant=tenant, user=owner, role=Membership.Role.OWNER)
        plan = plan or Plan.objects.order_by("monthly_price").first()
        if plan:
            Subscription.objects.create(
                tenant=tenant,
                plan=plan,
                status=Subscription.Status.ACTIVE,
                renews_at=timezone.now() + timezone.timedelta(days=30),
            )
        return tenant

    def add_member(self, tenant: Tenant, user, role: str = Membership.Role.MEMBER) -> Membership:
        subscription = tenant.current_subscription
        limit = subscription.plan.seat_limit if subscription else 1
        if tenant.seats_used >= limit:
            raise SeatLimitExceeded(f"Plan allows {limit} seats")
        membership, _ = Membership.objects.get_or_create(
            tenant=tenant, user=user, defaults={"role": role}
        )
        return membership

    def record_usage(self, tenant: Tenant, api_calls: int = 1, storage_mb: int = 0) -> UsageRecord:
        record, _ = UsageRecord.objects.get_or_create(tenant=tenant, day=timezone.localdate())
        subscription = tenant.current_subscription
        quota = subscription.plan.api_quota_per_day if subscription else 1_000
        if record.api_calls + api_calls > quota:
            raise QuotaExceeded(f"Daily quota of {quota} calls exhausted")
        record.api_calls += api_calls
        record.storage_mb += storage_mb
        record.save(update_fields=["api_calls", "storage_mb", "updated_at"])
        return record
