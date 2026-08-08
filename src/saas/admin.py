from django.contrib import admin

from .models import Membership, Plan, Subscription, Tenant, UsageRecord


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "owner", "region", "is_active", "seats_used")
    list_filter = ("is_active", "region")
    search_fields = ("name", "slug")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("tenant", "plan", "status", "renews_at")
    list_filter = ("status", "plan")


admin.site.register([Plan, Membership, UsageRecord])
