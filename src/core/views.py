"""Core MVT views (class-based) - marketing site, dashboard, ops endpoints."""
import json

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.generic import TemplateView, View

from .metrics import registry
from .services import PlatformDashboardService


class HomeView(TemplateView):
    """Animated marketing landing page for the unified platform."""

    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["modules"] = [
            {
                "slug": "ecommerce",
                "title": "E-Commerce Platform",
                "icon": "bag-check",
                "blurb": "Catalog, cart, checkout and payment-ready order lifecycle.",
                "url": "/shop/",
            },
            {
                "slug": "saas",
                "title": "Multi-Tenant SaaS",
                "icon": "layers",
                "blurb": "Tenant isolation, plans, subscriptions and seat management.",
                "url": "/saas/",
            },
            {
                "slug": "gateway",
                "title": "API Gateway",
                "icon": "diagram-3",
                "blurb": "Service registry, routing, circuit breaking and health checks.",
                "url": "/gateway/",
            },
            {
                "slug": "analytics",
                "title": "Analytics Platform",
                "icon": "graph-up",
                "blurb": "Event pipeline, KPI snapshots and executive reporting.",
                "url": "/analytics/",
            },
            {
                "slug": "devops",
                "title": "DevOps Control Plane",
                "icon": "shield-check",
                "blurb": "CI/CD, containers, monitoring, security and runbooks.",
                "url": "/dashboard/",
            },
        ]
        return context


class DashboardView(LoginRequiredMixin, TemplateView):
    """Production dashboard combining every module's signals."""

    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        service = PlatformDashboardService()
        summary = service.summary()
        from src.analytics.services import AnalyticsService

        context.update(
            summary=summary,
            kpi_series=AnalyticsService().revenue_series(),
            kpi_series_json=json.dumps(AnalyticsService().revenue_series()),
            top_products=service.top_products(),
            generated_at=timezone.now(),
        )
        return context


class ArchitectureView(TemplateView):
    template_name = "core/architecture.html"


class HealthView(View):
    """Liveness/readiness probe consumed by Kubernetes and uptime monitors."""

    def get(self, request, *args, **kwargs):
        from django.db import connection

        checks = {"database": "ok"}
        status = 200
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception as exc:  # pragma: no cover - failure path
            checks["database"] = f"error: {exc}"
            status = 503
        from django.conf import settings

        return JsonResponse(
            {
                "status": "healthy" if status == 200 else "unhealthy",
                "timestamp": timezone.now().isoformat(),
                "service": "enterprise-platform",
                "version": settings.APP_VERSION,
                "environment": settings.ENVIRONMENT,
                "checks": checks,
            },
            status=status,
        )


class MetricsView(View):
    """Prometheus scrape endpoint."""

    def get(self, request, *args, **kwargs):
        return HttpResponse(registry.prometheus(), content_type="text/plain; version=0.0.4")
