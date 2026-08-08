"""Aggregation pipeline: raw events -> daily KPI snapshots -> reports."""
from __future__ import annotations

from decimal import Decimal

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from src.ecommerce.models import Order

from .models import Event, KPISnapshot


class AnalyticsService:
    def rollup(self, day=None) -> KPISnapshot:
        """Materialise one day of KPIs (idempotent; safe to re-run)."""
        day = day or timezone.localdate()
        orders = Order.objects.filter(created_at__date=day)
        revenue = orders.paid().aggregate(v=Sum("total_amount"))["v"] or Decimal("0.00")
        active_users = (
            Event.objects.filter(created_at__date=day)
            .exclude(actor=None)
            .values("actor")
            .distinct()
            .count()
        )
        snapshot, _ = KPISnapshot.objects.update_or_create(
            captured_for=day,
            defaults={
                "revenue": revenue,
                "orders": orders.count(),
                "active_users": active_users,
            },
        )
        return snapshot

    def funnel(self, days: int = 30) -> list[dict]:
        steps = ["product_view", "cart_add", "order_created", "order_paid"]
        counts = {
            row["name"]: row["total"]
            for row in Event.objects.since(days).values("name").annotate(total=Count("id"))
        }
        top = counts.get(steps[0], 0) or 1
        return [
            {
                "step": step.replace("_", " ").title(),
                "count": counts.get(step, 0),
                "pct": round(counts.get(step, 0) / top * 100, 1),
            }
            for step in steps
        ]

    def events_per_day(self, days: int = 14) -> list[dict]:
        return list(
            Event.objects.since(days)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(total=Count("id"))
            .order_by("day")
        )

    def revenue_series(self, limit: int = 14) -> list[dict]:
        rows = list(
            KPISnapshot.objects.order_by("-captured_for")[:limit].values(
                "captured_for", "revenue", "orders", "active_users"
            )
        )[::-1]
        return [
            {
                "date": row["captured_for"].isoformat(),
                "revenue": float(row["revenue"]),
                "orders": row["orders"],
                "active_users": row["active_users"],
            }
            for row in rows
        ]
