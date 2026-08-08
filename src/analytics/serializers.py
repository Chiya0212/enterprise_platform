from rest_framework import serializers

from .models import Event, KPISnapshot, Report


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ("id", "name", "actor", "tenant", "payload", "created_at")
        read_only_fields = ("id", "created_at")


class KPISnapshotSerializer(serializers.ModelSerializer):
    class Meta:
        model = KPISnapshot
        fields = ("id", "captured_for", "revenue", "orders", "active_users",
                  "error_rate", "avg_response_ms")


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = ("id", "title", "kind", "definition", "created_at")
