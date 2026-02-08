# apps/inventory/tests/test_models.py

import pytest

from apps.products.tests.factories import ProductFactory
from apps.inventory.models import Inventory


@pytest.mark.django_db
class TestInventoryModel:
    def test_inventory_created_with_product(self):
        """Inventory is auto-created via signal when product is created."""
        product = ProductFactory()
        assert Inventory.objects.filter(product=product).exists()

    def test_available_quantity(self):
        product = ProductFactory()
        inventory = product.inventory
        inventory.quantity = 100
        inventory.reserved_quantity = 20
        inventory.save()
        assert inventory.available_quantity == 80

    def test_is_in_stock(self):
        product = ProductFactory()
        inventory = product.inventory
        inventory.quantity = 10
        inventory.save()
        assert inventory.is_in_stock is True

        inventory.quantity = 0
        inventory.save()
        assert inventory.is_in_stock is False

    def test_is_low_stock(self):
        product = ProductFactory()
        inventory = product.inventory
        inventory.quantity = 5
        inventory.low_stock_threshold = 10
        inventory.save()
        assert inventory.is_low_stock is True

        inventory.quantity = 50
        inventory.save()
        assert inventory.is_low_stock is False

    def test_stock_status(self):
        product = ProductFactory()
        inventory = product.inventory
        inventory.low_stock_threshold = 10

        inventory.quantity = 0
        inventory.save()
        assert inventory.stock_status == "out_of_stock"

        inventory.quantity = 5
        inventory.save()
        assert inventory.stock_status == "low_stock"

        inventory.quantity = 50
        inventory.save()
        assert inventory.stock_status == "in_stock"

    def test_inventory_str(self):
        product = ProductFactory(name="Test Product")
        inventory = product.inventory
        inventory.quantity = 50
        inventory.save()
        assert "Test Product" in str(inventory)
        assert "50" in str(inventory)
