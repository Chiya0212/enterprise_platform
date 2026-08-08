from django.urls import path

from . import api_views

urlpatterns = [
    path("health/", api_views.HealthAPIView.as_view(), name="api-health"),
    path("summary/", api_views.PlatformSummaryAPIView.as_view(), name="api-summary"),
    path("audit/", api_views.AuditLogListAPIView.as_view(), name="api-audit"),
]
