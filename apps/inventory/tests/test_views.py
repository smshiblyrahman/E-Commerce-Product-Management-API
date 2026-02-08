# apps/inventory/tests/test_views.py

import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.tests.factories import ManagerFactory, UserFactory
from apps.products.tests.factories import ProductFactory


@pytest.mark.django_db
class TestInventoryEndpoints:
    def setup_method(self):
        self.client = APIClient()
        self.manager = ManagerFactory()
        self.viewer = UserFactory()
        self.product = ProductFactory()
        self.inventory = self.product.inventory
        self.inventory.quantity = 50
        self.inventory.save()

    def test_list_inventory_as_manager(self):
        self.client.force_authenticate(user=self.manager)
        response = self.client.get(reverse("inventory:inventory-list"))
        assert response.status_code == status.HTTP_200_OK

    def test_list_inventory_as_viewer_forbidden(self):
        self.client.force_authenticate(user=self.viewer)
        response = self.client.get(reverse("inventory:inventory-list"))
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_add_stock(self):
        self.client.force_authenticate(user=self.manager)
        url = reverse("inventory:add-stock", kwargs={"product_slug": self.product.slug})
        response = self.client.post(url, {"quantity": 20, "reference": "PO-100"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["inventory"]["quantity"] == 70

    def test_remove_stock(self):
        self.client.force_authenticate(user=self.manager)
        url = reverse("inventory:remove-stock", kwargs={"product_slug": self.product.slug})
        response = self.client.post(url, {"quantity": 5})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["inventory"]["quantity"] == 45

    def test_remove_stock_insufficient(self):
        self.client.force_authenticate(user=self.manager)
        url = reverse("inventory:remove-stock", kwargs={"product_slug": self.product.slug})
        response = self.client.post(url, {"quantity": 999})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_adjust_stock(self):
        self.client.force_authenticate(user=self.manager)
        url = reverse("inventory:adjust-stock", kwargs={"product_slug": self.product.slug})
        response = self.client.post(url, {"new_quantity": 100, "notes": "Recount"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data["inventory"]["quantity"] == 100

    def test_stock_movement_history(self):
        self.client.force_authenticate(user=self.manager)
        # Create some movements
        add_url = reverse("inventory:add-stock", kwargs={"product_slug": self.product.slug})
        self.client.post(add_url, {"quantity": 10})
        self.client.post(add_url, {"quantity": 5})

        response = self.client.get(
            reverse("inventory:movement-list"),
            {"product": self.product.slug},
        )
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 2

    def test_low_stock_alerts(self):
        self.client.force_authenticate(user=self.manager)
        # Set quantity to trigger low stock
        self.inventory.quantity = 5
        self.inventory.low_stock_threshold = 10
        self.inventory.save()

        response = self.client.get(reverse("inventory:low-stock-alerts"))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] >= 1
