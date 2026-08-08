from decimal import Decimal

import pytest

from src.analytics.models import Event
from src.analytics.services import AnalyticsService
from src.ecommerce.services import CartService, OrderService


@pytest.mark.django_db
def test_event_log_records_actor(user):
    event = Event.log("product_view", user=user, sku="SKU-1")
    assert event.actor == user
    assert event.payload["sku"] == "SKU-1"
    assert Event.objects.named("product_view").count() == 1
    assert Event.objects.since(1).count() == 1


@pytest.mark.django_db
def test_rollup_is_idempotent(user, product):
    CartService(user).add(product, 1)
    order = OrderService().checkout(user)
    OrderService().pay(order)
    service = AnalyticsService()
    first = service.rollup()
    second = service.rollup()
    assert first.pk == second.pk
    assert second.revenue == Decimal(order.total_amount)
    assert second.orders == 1
    assert second.active_users >= 1


@pytest.mark.django_db
def test_funnel_percentages(user):
    for _ in range(4):
        Event.log("product_view", user=user)
    Event.log("cart_add", user=user)
    funnel = AnalyticsService().funnel()
    assert funnel[0]["count"] == 4
    assert funnel[1]["pct"] == 25.0


@pytest.mark.django_db
def test_series_helpers(kpi, user):
    Event.log("product_view", user=user)
    service = AnalyticsService()
    assert service.revenue_series()[0]["orders"] == 4
    assert service.events_per_day()[0]["total"] == 1
