"""Shared pytest fixtures."""
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from src.analytics.models import KPISnapshot
from src.ecommerce.models import Category, Product
from src.gateway.models import Route, Service
from src.saas.models import Plan
from src.saas.services import TenantService

User = get_user_model()


@pytest.fixture
def password():
    return "Sup3r-Secret-Pass"


@pytest.fixture
def user(db, password):
    return User.objects.create_user("member@platform.io", password, first_name="Mem")


@pytest.fixture
def admin_user(db, password):
    return User.objects.create_superuser("root@platform.io", password)


@pytest.fixture
def category(db):
    return Category.objects.create(name="Compute")


@pytest.fixture
def product(db, category):
    return Product.objects.create(
        category=category, name="Edge Node", sku="SKU-1", price=Decimal("1200.00"), stock=25
    )


@pytest.fixture
def plan(db):
    return Plan.objects.create(name="Growth", tier=Plan.Tier.GROWTH,
                               monthly_price=Decimal("99.00"), seat_limit=3, api_quota_per_day=100)


@pytest.fixture
def tenant(db, admin_user, plan):
    return TenantService().provision(admin_user, "Acme Corp", plan)


@pytest.fixture
def service(db):
    return Service.objects.create(name="commerce-service", base_url="http://commerce:8002")


@pytest.fixture
def route(db, service):
    return Route.objects.create(service=service, path_prefix="/api/v1/commerce",
                                methods="GET,POST", timeout_ms=500)


@pytest.fixture
def kpi(db):
    from django.utils import timezone

    return KPISnapshot.objects.create(captured_for=timezone.localdate(), revenue=Decimal("100.00"),
                                      orders=4, active_users=10)


@pytest.fixture
def auth_client(client, user, password):
    client.login(username=user.email, password=password)
    return client


@pytest.fixture
def api_client(db):
    from rest_framework.test import APIClient

    return APIClient()
