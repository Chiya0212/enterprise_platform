from django.contrib import admin

from .models import CircuitBreaker, Route, Service, UpstreamCall


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "version", "status", "owner_team", "last_checked_at")
    list_filter = ("status", "owner_team")


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ("path_prefix", "service", "methods", "is_enabled", "rate_limit_per_minute")
    list_filter = ("is_enabled", "service")


admin.site.register([UpstreamCall, CircuitBreaker])
