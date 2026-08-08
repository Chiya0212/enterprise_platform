import pytest

from src.gateway.models import CircuitBreaker, Service
from src.gateway.services import CircuitOpen, GatewayService, RouteNotFound


@pytest.mark.django_db
def test_resolve_route(route):
    gateway = GatewayService(transport=lambda *a, **k: 200)
    assert gateway.resolve("/api/v1/commerce/products", "GET") == route


@pytest.mark.django_db
def test_resolve_unknown_route_raises(route):
    gateway = GatewayService(transport=lambda *a, **k: 200)
    with pytest.raises(RouteNotFound):
        gateway.resolve("/nope", "GET")
    with pytest.raises(RouteNotFound):
        gateway.resolve("/api/v1/commerce", "PATCH")


@pytest.mark.django_db
def test_dispatch_records_call_and_health(route):
    gateway = GatewayService(transport=lambda url, method, timeout: 200)
    call = gateway.dispatch("/api/v1/commerce/products", "GET", correlation_id="abc")
    route.service.refresh_from_db()
    assert call.status_code == 200
    assert call.latency_ms >= 0
    assert route.service.status == Service.Status.HEALTHY


@pytest.mark.django_db
def test_breaker_opens_after_threshold_and_fails_fast(route):
    gateway = GatewayService(transport=lambda url, method, timeout: 500)
    breaker = gateway.breaker_for(route.service)
    breaker.failure_threshold = 2
    breaker.save()
    gateway.dispatch("/api/v1/commerce/x")
    gateway.dispatch("/api/v1/commerce/x")
    breaker.refresh_from_db()
    assert breaker.state == CircuitBreaker.State.OPEN
    with pytest.raises(CircuitOpen):
        gateway.dispatch("/api/v1/commerce/x")


@pytest.mark.django_db
def test_breaker_half_open_after_cooldown(route):
    gateway = GatewayService(transport=lambda url, method, timeout: 200)
    breaker = gateway.breaker_for(route.service)
    breaker.state = CircuitBreaker.State.OPEN
    breaker.cooldown_seconds = 0
    from django.utils import timezone

    breaker.opened_at = timezone.now()
    breaker.save()
    assert breaker.allows_traffic()
    call = gateway.dispatch("/api/v1/commerce/x")
    breaker.refresh_from_db()
    assert call.status_code == 200
    assert breaker.state == CircuitBreaker.State.CLOSED


@pytest.mark.django_db
def test_transport_exception_marks_service_down(route):
    def boom(*args, **kwargs):
        raise TimeoutError("upstream timeout")

    gateway = GatewayService(transport=boom)
    with pytest.raises(TimeoutError):
        gateway.dispatch("/api/v1/commerce/x")
    route.service.refresh_from_db()
    assert route.service.status == Service.Status.DOWN
