from drf_spectacular.utils import extend_schema
from rest_framework import viewsets

from src.accounts.permissions import RolePermission

from .models import CircuitBreaker, Route, Service, UpstreamCall
from .serializers import (
    CircuitBreakerSerializer,
    RouteSerializer,
    ServiceSerializer,
    UpstreamCallSerializer,
)


@extend_schema(tags=["Gateway"])
class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.prefetch_related("routes")
    serializer_class = ServiceSerializer
    permission_classes = [RolePermission]
    allowed_roles = ("admin", "manager")


@extend_schema(tags=["Gateway"])
class RouteViewSet(viewsets.ModelViewSet):
    queryset = Route.objects.select_related("service")
    serializer_class = RouteSerializer
    permission_classes = [RolePermission]
    allowed_roles = ("admin", "manager")


@extend_schema(tags=["Gateway"])
class UpstreamCallViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UpstreamCall.objects.select_related("route")
    serializer_class = UpstreamCallSerializer


@extend_schema(tags=["Gateway"])
class CircuitBreakerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CircuitBreaker.objects.select_related("service")
    serializer_class = CircuitBreakerSerializer
