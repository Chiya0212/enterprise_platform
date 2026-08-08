from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets

from .models import Plan, Subscription, Tenant, UsageRecord
from .serializers import (
    PlanSerializer,
    SubscriptionSerializer,
    TenantSerializer,
    UsageRecordSerializer,
)
from .services import TenantService


@extend_schema(tags=["SaaS"])
class PlanViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Plan.objects.all()
    serializer_class = PlanSerializer
    permission_classes = [permissions.AllowAny]


@extend_schema(tags=["SaaS"])
class TenantViewSet(viewsets.ModelViewSet):
    serializer_class = TenantSerializer

    def get_queryset(self):
        qs = Tenant.objects.prefetch_related("subscriptions__plan", "memberships")
        if self.request.user.has_platform_role("admin"):
            return qs
        return qs.filter(memberships__user=self.request.user).distinct()

    def perform_create(self, serializer):
        tenant = TenantService().provision(self.request.user, serializer.validated_data["name"])
        serializer.instance = tenant


@extend_schema(tags=["SaaS"])
class SubscriptionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SubscriptionSerializer

    def get_queryset(self):
        return Subscription.objects.select_related("plan", "tenant")


@extend_schema(tags=["SaaS"])
class UsageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UsageRecordSerializer
    queryset = UsageRecord.objects.select_related("tenant")
