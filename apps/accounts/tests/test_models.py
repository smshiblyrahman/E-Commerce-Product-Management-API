# apps/accounts/tests/test_models.py

import pytest
from django.contrib.auth import get_user_model

from .factories import UserFactory, AdminFactory, ManagerFactory

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    def test_create_user(self):
        user = UserFactory()
        assert user.email is not None
        assert user.is_active is True
        assert user.role == "viewer"

    def test_create_admin(self):
        admin = AdminFactory()
        assert admin.role == "admin"
        assert admin.is_staff is True
        assert admin.is_admin is True

    def test_create_manager(self):
        manager = ManagerFactory()
        assert manager.role == "manager"
        assert manager.is_manager is True

    def test_full_name(self):
        user = UserFactory(first_name="John", last_name="Doe")
        assert user.full_name == "John Doe"

    def test_email_normalized(self):
        user = User.objects.create_user(
            email="Test@EXAMPLE.com",
            password="TestPass123!",
            first_name="Test",
            last_name="User",
        )
        assert user.email == "Test@example.com"

    def test_create_superuser(self):
        superuser = User.objects.create_superuser(
            email="super@example.com",
            password="SuperPass123!",
            first_name="Super",
            last_name="User",
        )
        assert superuser.is_superuser is True
        assert superuser.is_staff is True
        assert superuser.role == "admin"

    def test_user_str(self):
        user = UserFactory(email="test@example.com", role="viewer")
        assert "test@example.com" in str(user)
        assert "Viewer" in str(user)
