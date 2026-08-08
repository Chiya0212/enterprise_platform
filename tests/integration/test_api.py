"""Integration tests exercising the REST API through DRF."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_endpoint_is_public(api_client):
    response = api_client.get("/api/v1/ops/health/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.django_db
def test_openapi_schema_is_served(api_client):
    response = api_client.get("/api/schema/")
    assert response.status_code == 200
    assert b"Enterprise Platform API" in response.content


@pytest.mark.django_db
def test_jwt_login_and_me(api_client, user, password):
    tokens = api_client.post("/api/v1/auth/token/",
                             {"email": user.email, "password": password}, format="json")
    assert tokens.status_code == 200, tokens.content
    access = tokens.json()["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me = api_client.get("/api/v1/auth/me/")
    assert me.status_code == 200
    assert me.json()["email"] == user.email


@pytest.mark.django_db
def test_registration_endpoint(api_client):
    response = api_client.post("/api/v1/auth/register/", {
        "email": "new@platform.io", "password": "Strong-Pass-123"}, format="json")
    assert response.status_code == 201


@pytest.mark.django_db
def test_products_require_auth_for_writes(api_client, user, category, password):
    unauth = api_client.post("/api/v1/commerce/products/", {}, format="json")
    assert unauth.status_code in (401, 403)
    api_client.force_authenticate(user=user)
    created = api_client.post("/api/v1/commerce/products/", {
        "name": "New Node", "sku": "SKU-9", "price": "10.00", "stock": 3,
        "category": str(category.id)}, format="json")
    assert created.status_code == 201, created.content


@pytest.mark.django_db
def test_product_price_validation(api_client, admin_user, category):
    api_client.force_authenticate(user=admin_user)
    response = api_client.post("/api/v1/commerce/products/", {
        "name": "Bad", "sku": "SKU-B", "price": "0.00", "stock": 1,
        "category": str(category.id)}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_checkout_api_flow(api_client, user, product):
    from src.ecommerce.services import CartService

    CartService(user).add(product, 2)
    api_client.force_authenticate(user=user)
    response = api_client.post("/api/v1/commerce/checkout/", {"shipping_address": "HQ"},
                               format="json")
    assert response.status_code == 201, response.content
    assert response.json()["items"][0]["quantity"] == 2

    empty = api_client.post("/api/v1/commerce/checkout/", {}, format="json")
    assert empty.status_code == 400


@pytest.mark.django_db
def test_orders_are_scoped_to_customer(api_client, user, admin_user, product):
    from src.ecommerce.services import CartService, OrderService

    CartService(admin_user).add(product, 1)
    OrderService().checkout(admin_user)
    api_client.force_authenticate(user=user)
    assert api_client.get("/api/v1/commerce/orders/").json()["count"] == 0
    api_client.force_authenticate(user=admin_user)
    assert api_client.get("/api/v1/commerce/orders/").json()["count"] == 1


@pytest.mark.django_db
def test_gateway_api_requires_privileged_role(api_client, user, admin_user, service):
    api_client.force_authenticate(user=user)
    assert api_client.get("/api/v1/gateway/services/").status_code == 403
    api_client.force_authenticate(user=admin_user)
    assert api_client.get("/api/v1/gateway/services/").status_code == 200


@pytest.mark.django_db
def test_saas_plans_public_and_tenants_scoped(api_client, plan, tenant, user, admin_user):
    assert api_client.get("/api/v1/saas/plans/").status_code == 200
    api_client.force_authenticate(user=user)
    assert api_client.get("/api/v1/saas/tenants/").json()["count"] == 0
    api_client.force_authenticate(user=admin_user)
    assert api_client.get("/api/v1/saas/tenants/").json()["count"] == 1


@pytest.mark.django_db
def test_analytics_event_ingest_and_funnel(api_client, user):
    api_client.force_authenticate(user=user)
    created = api_client.post("/api/v1/analytics/events/",
                              {"name": "product_view", "payload": {"sku": "SKU-1"}}, format="json")
    assert created.status_code == 201
    funnel = api_client.get("/api/v1/analytics/funnel/?days=7")
    assert funnel.status_code == 200
    assert funnel.json()["funnel"][0]["count"] == 1


@pytest.mark.django_db
def test_ops_summary_and_audit_permissions(api_client, user, admin_user):
    api_client.force_authenticate(user=user)
    assert api_client.get("/api/v1/ops/summary/").status_code == 200
    assert api_client.get("/api/v1/ops/audit/").status_code == 403
    api_client.force_authenticate(user=admin_user)
    assert api_client.get("/api/v1/ops/audit/").status_code == 200
