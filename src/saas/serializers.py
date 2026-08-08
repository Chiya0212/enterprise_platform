from rest_framework import serializers

from .models import Membership, Plan, Subscription, Tenant, UsageRecord


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = ("id", "name", "tier", "monthly_price", "seat_limit",
                  "api_quota_per_day", "features")


class MembershipSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = Membership
        fields = ("id", "tenant", "user", "email", "role")


class SubscriptionSerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source="plan.name", read_only=True)

    class Meta:
        model = Subscription
        fields = ("id", "tenant", "plan", "plan_name", "status", "started_at", "renews_at")


class TenantSerializer(serializers.ModelSerializer):
    seats_used = serializers.IntegerField(read_only=True)
    subscription = SubscriptionSerializer(source="current_subscription", read_only=True)

    class Meta:
        model = Tenant
        fields = ("id", "name", "slug", "region", "is_active", "seats_used",
                  "subscription", "created_at")
        read_only_fields = ("id", "slug", "created_at")


class UsageRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = UsageRecord
        fields = ("id", "tenant", "day", "api_calls", "storage_mb")
