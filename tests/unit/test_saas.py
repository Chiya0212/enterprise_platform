import pytest

from src.saas.models import Membership, Subscription
from src.saas.services import QuotaExceeded, SeatLimitExceeded, TenantService


@pytest.mark.django_db
def test_provision_creates_owner_and_subscription(tenant, admin_user):
    assert tenant.slug == "acme-corp"
    assert tenant.memberships.get(user=admin_user).role == Membership.Role.OWNER
    assert tenant.current_subscription.status == Subscription.Status.ACTIVE


@pytest.mark.django_db
def test_seat_limit_enforced(tenant, user, django_user_model):
    service = TenantService()
    service.add_member(tenant, user)
    other = django_user_model.objects.create_user("third@platform.io", "Strong-Pass-123")
    service.add_member(tenant, other)
    fourth = django_user_model.objects.create_user("fourth@platform.io", "Strong-Pass-123")
    with pytest.raises(SeatLimitExceeded):
        service.add_member(tenant, fourth)


@pytest.mark.django_db
def test_usage_recording_and_quota(tenant):
    service = TenantService()
    record = service.record_usage(tenant, api_calls=90, storage_mb=10)
    assert record.api_calls == 90
    with pytest.raises(QuotaExceeded):
        service.record_usage(tenant, api_calls=50)


@pytest.mark.django_db
def test_mrr_aggregation(tenant):
    assert Subscription.objects.monthly_recurring_revenue() == tenant.current_subscription.plan.monthly_price
