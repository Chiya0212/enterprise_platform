import pytest
from django.test import override_settings

from src.saas.models import Tenant


@pytest.mark.django_db
def test_request_id_and_timing_headers(client):
    response = client.get("/health/")
    assert response.status_code == 200
    assert response["X-Request-ID"]
    assert float(response["X-Response-Time-ms"]) >= 0


@pytest.mark.django_db
def test_security_headers_present(client):
    response = client.get("/")
    assert "Content-Security-Policy" in response
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Cross-Origin-Opener-Policy"] == "same-origin"


@pytest.mark.django_db
@override_settings(RATE_LIMIT_REQUESTS=3)
def test_rate_limit_blocks_burst(client):
    from django.core.cache import cache

    cache.clear()
    statuses = [client.get("/api/v1/ops/health/").status_code for _ in range(6)]
    assert 429 in statuses
    cache.clear()


@pytest.mark.django_db
def test_tenant_resolved_from_header(client, tenant):
    response = client.get("/", headers={"x-tenant": tenant.slug})
    assert response.status_code == 200
    assert response.context["active_tenant"] == tenant


@pytest.mark.django_db
def test_tenant_absent_for_unknown_slug(client):
    response = client.get("/", headers={"x-tenant": "missing"})
    assert response.context["active_tenant"] is None
    assert Tenant.objects.count() == 0
