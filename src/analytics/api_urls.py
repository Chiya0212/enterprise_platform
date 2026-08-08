from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.register("events", api_views.EventViewSet, basename="event")
router.register("kpis", api_views.KPIViewSet, basename="kpi")
router.register("reports", api_views.ReportViewSet, basename="report")

urlpatterns = [
    path("funnel/", api_views.FunnelAPIView.as_view(), name="api-funnel"),
    path("", include(router.urls)),
]
