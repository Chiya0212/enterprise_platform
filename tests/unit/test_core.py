"""Unit tests for shared core primitives."""
import pytest

from src.core.logging import JsonFormatter
from src.core.metrics import MetricsRegistry
from src.core.models import AuditLog


def test_registry_counts_and_percentiles():
    registry = MetricsRegistry()
    for latency in range(1, 101):
        registry.observe_latency(latency)
        registry.incr("http_requests_total", method="GET", status="200")
    registry.incr("http_requests_total", method="GET", status="500")
    snapshot = registry.snapshot()
    assert snapshot["requests_total"] == 101
    assert snapshot["p95_response_ms"] >= snapshot["avg_response_ms"]
    assert 0 < snapshot["error_rate"] < 2


def test_registry_prometheus_exposition():
    registry = MetricsRegistry()
    registry.incr("http_requests_total", method="POST", status="201")
    text = registry.prometheus()
    assert "http_requests_total" in text
    assert 'status="201"' in text
    registry.reset()
    assert registry.snapshot()["requests_total"] == 0


def test_json_formatter_includes_extras():
    import logging

    record = logging.LogRecord("t", logging.INFO, __file__, 1, "hello", None, None)
    record.request_id = "abc"
    payload = JsonFormatter().format(record)
    assert '"request_id": "abc"' in payload
    assert '"message": "hello"' in payload


@pytest.mark.django_db
def test_audit_log_record(rf, user):
    request = rf.get("/")
    request.user = user
    entry = AuditLog.record(request, AuditLog.Action.LOGIN, "accounts.User", ip="1.1.1.1")
    assert entry.actor == user
    assert entry.detail["ip"] == "1.1.1.1"
    assert str(entry).startswith("login")
