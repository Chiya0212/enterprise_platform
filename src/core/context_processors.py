"""Template context shared by every MVT page."""
from django.conf import settings

from .metrics import registry


def platform_context(request):
    return {
        "APP_VERSION": settings.APP_VERSION,
        "ENVIRONMENT": settings.ENVIRONMENT,
        "active_tenant": getattr(request, "tenant", None),
        "live_metrics": registry.snapshot(),
    }
