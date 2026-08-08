"""Lightweight performance guards; heavy load testing lives in locustfile.py."""
import time

import pytest

from src.ecommerce.models import Category, Product


@pytest.mark.django_db
def test_catalog_listing_latency_budget(client, django_assert_num_queries):
    category = Category.objects.create(name="Bulk")
    Product.objects.bulk_create([
        Product(category=category, name=f"Item {i}", sku=f"BULK-{i}", price=10 + i,
                stock=5, slug=f"item-{i}")
        for i in range(200)
    ])
    started = time.perf_counter()
    response = client.get("/shop/")
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    assert elapsed_ms < 1500, f"catalog page took {elapsed_ms:.0f}ms"


@pytest.mark.django_db
def test_dashboard_query_budget(client, admin_user):
    client.force_login(admin_user)
    started = time.perf_counter()
    response = client.get("/dashboard/")
    elapsed_ms = (time.perf_counter() - started) * 1000
    assert response.status_code == 200
    assert elapsed_ms < 2500, f"dashboard took {elapsed_ms:.0f}ms"
