"""Cross-cutting HTTP middleware: observability, throttling, security, tenancy."""
from __future__ import annotations

import logging
import time
import uuid

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

from .metrics import registry

logger = logging.getLogger("platform.audit")


class RequestLoggingMiddleware:
    """Attach a correlation id, log structured access lines, record metrics."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        started = time.perf_counter()
        response = self.get_response(request)
        duration_ms = (time.perf_counter() - started) * 1000
        response["X-Request-ID"] = request.request_id
        response["X-Response-Time-ms"] = f"{duration_ms:.2f}"
        registry.observe_latency(duration_ms)
        registry.incr(
            "http_requests_total",
            method=request.method,
            status=str(response.status_code),
        )
        logger.info(
            "request handled",
            extra={
                "request_id": request.request_id,
                "path": request.path,
                "method": request.method,
                "status": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "user_id": getattr(getattr(request, "user", None), "id", None),
            },
        )
        return response


class RateLimitMiddleware:
    """Fixed-window per-IP rate limiting for API traffic."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.limit = settings.RATE_LIMIT_REQUESTS
        self.window = settings.RATE_LIMIT_WINDOW_SECONDS

    def _client_ip(self, request) -> str:
        forwarded = request.headers.get("X-Forwarded-For", "")
        return forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR", "unknown")

    def __call__(self, request):
        if request.path.startswith("/api/"):
            key = f"ratelimit:{self._client_ip(request)}:{int(time.time() // self.window)}"
            cache.add(key, 0, self.window)
            try:
                hits = cache.incr(key)
            except ValueError:  # key expired between add and incr
                cache.set(key, 1, self.window)
                hits = 1
            if hits > self.limit:
                registry.incr("http_requests_total", method=request.method, status="429")
                return JsonResponse(
                    {"detail": "Rate limit exceeded", "limit": self.limit, "window_s": self.window},
                    status=429,
                )
        return self.get_response(request)


class SecurityHeadersMiddleware:
    """Baseline hardening headers, including a strict CSP."""

    CSP = (
        "default-src 'self'; "
        "img-src 'self' data:; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "frame-ancestors 'none'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.setdefault("Content-Security-Policy", self.CSP)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        return response


class TenantMiddleware:
    """Resolve the active SaaS tenant from subdomain, header, or membership."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from src.saas.models import Tenant

        slug = request.headers.get("X-Tenant")
        host = request.get_host().split(":")[0]
        if not slug and host.count(".") >= 2:
            slug = host.split(".")[0]
        tenant = None
        if slug:
            tenant = Tenant.objects.filter(slug=slug, is_active=True).first()
        if tenant is None and getattr(request, "user", None) and request.user.is_authenticated:
            tenant = Tenant.objects.filter(memberships__user=request.user, is_active=True).first()
        request.tenant = tenant
        return self.get_response(request)
