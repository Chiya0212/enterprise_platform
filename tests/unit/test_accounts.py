import pytest

from src.accounts.models import APIKey, User


@pytest.mark.django_db
def test_create_user_normalises_email():
    user = User.objects.create_user("Mixed@Case.IO", "Strong-Pass-123")
    assert user.email == "mixed@case.io"
    assert user.check_password("Strong-Pass-123")
    assert user.role == User.Role.CUSTOMER


@pytest.mark.django_db
def test_create_user_requires_email():
    with pytest.raises(ValueError):
        User.objects.create_user("", "x")


@pytest.mark.django_db
def test_superuser_has_admin_role():
    admin = User.objects.create_superuser("boss@platform.io", "Strong-Pass-123")
    assert admin.is_staff and admin.is_superuser
    assert admin.has_platform_role("analyst")


@pytest.mark.django_db
def test_display_name_falls_back_to_email(user):
    user.first_name = ""
    user.last_name = ""
    assert user.display_name == "member"


@pytest.mark.django_db
def test_api_key_issue_and_verify(user):
    key, raw = APIKey.issue(user, "ci")
    assert key.prefix == raw[:8]
    assert key.verify(raw)
    assert not key.verify("wrong")
    assert "ci" in str(key)
