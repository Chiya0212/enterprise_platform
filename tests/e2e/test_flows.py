"""End-to-end MVT journeys driven through the Django test client."""
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_public_pages_render(client):
    for url in ["/", "/architecture/", "/shop/", "/saas/plans/", "/health/", "/metrics/"]:
        assert client.get(url).status_code == 200, url


@pytest.mark.django_db
def test_dashboard_requires_login(client):
    response = client.get(reverse("core:dashboard"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_signup_login_logout_journey(client, django_user_model):
    signup = client.post(reverse("accounts:signup"), {
        "email": "journey@platform.io", "first_name": "Jo", "last_name": "Urney",
        "job_title": "SRE", "password1": "Strong-Pass-123", "password2": "Strong-Pass-123",
    })
    assert signup.status_code == 302
    assert django_user_model.objects.filter(email="journey@platform.io").exists()
    assert client.get(reverse("core:dashboard")).status_code == 200
    assert client.post(reverse("accounts:logout")).status_code == 302


@pytest.mark.django_db
def test_full_purchase_journey(client, user, password, product):
    client.login(username=user.email, password=password)
    add = client.post(reverse("ecommerce:cart-add", args=[product.slug]), {"quantity": 2})
    assert add.status_code == 302
    cart = client.get(reverse("ecommerce:cart"))
    assert cart.context["cart"].item_count == 2
    checkout = client.post(reverse("ecommerce:checkout"), {"shipping_address": "HQ"})
    assert checkout.status_code == 302
    orders = client.get(reverse("ecommerce:orders"))
    assert orders.context["orders"].count() == 1
    detail = client.get(orders.context["orders"][0].get_absolute_url()) if hasattr(
        orders.context["orders"][0], "get_absolute_url") else client.get(
        reverse("ecommerce:order-detail", args=[orders.context["orders"][0].pk]))
    assert detail.status_code == 200


@pytest.mark.django_db
def test_out_of_stock_is_reported(client, user, password, product):
    client.login(username=user.email, password=password)
    response = client.post(reverse("ecommerce:cart-add", args=[product.slug]),
                           {"quantity": 999}, follow=True)
    assert any("out of stock" in str(m).lower() or "left" in str(m).lower()
               for m in response.context["messages"])


@pytest.mark.django_db
def test_saas_console_journey(client, admin_user, password, plan):
    client.force_login(admin_user)
    created = client.post(reverse("saas:tenants"), {"name": "Globex", "plan": str(plan.pk)})
    assert created.status_code == 302
    listing = client.get(reverse("saas:tenants"))
    assert listing.context["tenants"].count() == 1
    tenant = listing.context["tenants"][0]
    detail = client.get(reverse("saas:tenant-detail", args=[tenant.slug]))
    assert detail.status_code == 200
    invite = client.post(reverse("saas:tenant-detail", args=[tenant.slug]),
                         {"email": "nobody@platform.io", "role": "member"}, follow=True)
    assert any("no platform user" in str(m).lower() for m in invite.context["messages"])


@pytest.mark.django_db
def test_gateway_and_analytics_consoles(client, admin_user, route, kpi):
    client.force_login(admin_user)
    assert client.get(reverse("gateway:services")).status_code == 200
    assert client.get(reverse("gateway:routes")).status_code == 200
    assert client.get(reverse("gateway:service-detail", args=[route.service.pk])).status_code == 200
    assert client.get(reverse("analytics:dashboard")).status_code == 200
    assert client.get(reverse("analytics:events")).status_code == 200


@pytest.mark.django_db
def test_api_key_issuance_page(client, user, password):
    client.login(username=user.email, password=password)
    response = client.post(reverse("accounts:api-keys"), {"label": "ci"}, follow=True)
    assert response.status_code == 200
    assert user.api_keys.count() == 1


@pytest.mark.django_db
def test_profile_and_password_pages(client, user, password):
    client.login(username=user.email, password=password)
    assert client.get(reverse("accounts:profile")).status_code == 200
    updated = client.post(reverse("accounts:profile"),
                          {"first_name": "New", "last_name": "Name", "job_title": "Lead"})
    assert updated.status_code == 302
    assert client.get(reverse("accounts:password-change")).status_code == 200


@pytest.mark.django_db
def test_seed_command_populates_platform():
    from io import StringIO

    from django.core.management import call_command

    from src.ecommerce.models import Product
    from src.saas.models import Tenant

    out = StringIO()
    call_command("seed_demo", "--products", "6", "--orders", "4", stdout=out)
    assert Product.objects.count() >= 6
    assert Tenant.objects.count() >= 1
    call_command("rollup_kpis", "--days", "2", stdout=out)
    assert "rolled up" in out.getvalue()
