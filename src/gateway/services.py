"""Gateway routing with circuit breaking and latency accounting."""
from __future__ import annotations

import time

from django.utils import timezone

from .models import CircuitBreaker, Route, Service, UpstreamCall


class RouteNotFound(Exception):
    """No enabled route matches the requested path."""


class CircuitOpen(Exception):
    """Upstream is unhealthy; fail fast instead of piling on load."""


class GatewayService:
    """Resolves routes and records upstream telemetry.

    ``transport`` is injectable so tests never hit the network.
    """

    def __init__(self, transport=None):
        self.transport = transport or self._default_transport

    def _default_transport(self, url: str, method: str, timeout_ms: int) -> int:
        import requests

        response = requests.request(method, url, timeout=timeout_ms / 1000)
        return response.status_code

    def resolve(self, path: str, method: str = "GET") -> Route:
        for route in Route.objects.filter(is_enabled=True).select_related("service"):
            if path.startswith(route.path_prefix) and route.allows(method):
                return route
        raise RouteNotFound(f"No route for {method} {path}")

    def breaker_for(self, service: Service) -> CircuitBreaker:
        breaker, _ = CircuitBreaker.objects.get_or_create(service=service)
        return breaker

    def dispatch(self, path: str, method: str = "GET", correlation_id: str = "") -> UpstreamCall:
        route = self.resolve(path, method)
        breaker = self.breaker_for(route.service)
        if not breaker.allows_traffic():
            raise CircuitOpen(f"{route.service.name} circuit is open")

        started = time.perf_counter()
        try:
            status_code = self.transport(
                f"{route.service.base_url.rstrip('/')}{path}", method, route.timeout_ms
            )
        except Exception:
            breaker.record_failure()
            route.service.status = Service.Status.DOWN
            route.service.last_checked_at = timezone.now()
            route.service.save(update_fields=["status", "last_checked_at", "updated_at"])
            raise
        latency_ms = (time.perf_counter() - started) * 1000

        if status_code >= 500:
            breaker.record_failure()
            route.service.status = Service.Status.DEGRADED
        else:
            breaker.record_success()
            route.service.status = Service.Status.HEALTHY
        route.service.last_checked_at = timezone.now()
        route.service.save(update_fields=["status", "last_checked_at", "updated_at"])

        return UpstreamCall.objects.create(
            route=route,
            method=method.upper(),
            status_code=status_code,
            latency_ms=round(latency_ms, 3),
            correlation_id=correlation_id,
        )
