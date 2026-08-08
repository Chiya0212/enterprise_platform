"""Ops API: health, aggregated summary, audit trail."""
from dataclasses import asdict

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AuditLog
from .serializers import AuditLogSerializer, HealthSerializer
from .services import PlatformDashboardService


class HealthAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=HealthSerializer, tags=["Ops"])
    def get(self, request):
        return Response(
            {
                "status": "healthy",
                "version": settings.APP_VERSION,
                "timestamp": timezone.now(),
            }
        )


class PlatformSummaryAPIView(APIView):
    @extend_schema(tags=["Ops"], description="Aggregated platform KPIs across all modules.")
    def get(self, request):
        return Response(asdict(PlatformDashboardService().summary()))


class AuditLogListAPIView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = AuditLog.objects.select_related("actor")

    @extend_schema(tags=["Ops"])
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
