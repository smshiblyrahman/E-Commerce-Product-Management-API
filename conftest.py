# conftest.py

import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    """Returns an API client for making requests."""
    return APIClient()


@pytest.fixture
def authenticated_client(api_client):
    """Returns a factory function to create authenticated API clients."""
    def _authenticated_client(user):
        api_client.force_authenticate(user=user)
        return api_client
    return _authenticated_client
