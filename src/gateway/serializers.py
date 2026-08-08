from rest_framework import serializers

from .models import CircuitBreaker, Route, Service, UpstreamCall


class RouteSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = Route
        fields = ("id", "service", "service_name", "path_prefix", "methods", "requires_auth",
                  "rate_limit_per_minute", "timeout_ms", "is_enabled")


class ServiceSerializer(serializers.ModelSerializer):
    routes = RouteSerializer(many=True, read_only=True)

    class Meta:
        model = Service
        fields = ("id", "name", "base_url", "owner_team", "version", "status",
                  "last_checked_at", "routes")


class UpstreamCallSerializer(serializers.ModelSerializer):
    class Meta:
        model = UpstreamCall
        fields = ("id", "route", "method", "status_code", "latency_ms",
                  "correlation_id", "created_at")


class CircuitBreakerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CircuitBreaker
        fields = ("id", "service", "state", "failure_count", "failure_threshold",
                  "opened_at", "cooldown_seconds")
