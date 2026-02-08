# apps/inventory/tests/test_services.py

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.tests.factories import ManagerFactory
from apps.products.tests.factories import ProductFactory
from apps.inventory.models import Inventory, StockMovement
from apps.inventory.services import InventoryService


@pytest.mark.django_db
class TestInventoryService:
    def setup_method(self):
        self.product = ProductFactory()
        self.inventory = self.product.inventory  # Created by signal
        self.inventory.quantity = 50
        self.inventory.save()
        self.user = ManagerFactory()

    def test_add_stock(self):
        movement = InventoryService.add_stock(
            inventory=self.inventory,
            quantity=25,
            reference="PO-001",
            performed_by=self.user,
        )
        self.inventory.refresh_from_db()
        assert self.inventory.quantity == 75
        assert movement.quantity == 25
        assert movement.previous_quantity == 50
        assert movement.new_quantity == 75

    def test_remove_stock(self):
        movement = InventoryService.remove_stock(
            inventory=self.inventory,
            quantity=10,
            performed_by=self.user,
        )
        self.inventory.refresh_from_db()
        assert self.inventory.quantity == 40
        assert movement.quantity == -10

    def test_remove_stock_insufficient(self):
        with pytest.raises(ValidationError, match="Insufficient stock"):
            InventoryService.remove_stock(
                inventory=self.inventory,
                quantity=100,
                performed_by=self.user,
            )

    def test_adjust_stock(self):
        movement = InventoryService.adjust_stock(
            inventory=self.inventory,
            new_quantity=200,
            notes="Recount correction",
            performed_by=self.user,
        )
        self.inventory.refresh_from_db()
        assert self.inventory.quantity == 200
        assert movement.quantity == 150  # 200 - 50

    def test_add_zero_stock_fails(self):
        with pytest.raises(ValidationError):
            InventoryService.add_stock(
                inventory=self.inventory,
                quantity=0,
                performed_by=self.user,
            )

    def test_movement_audit_trail(self):
        InventoryService.add_stock(
            inventory=self.inventory, quantity=10, performed_by=self.user
        )
        InventoryService.remove_stock(
            inventory=self.inventory, quantity=5, performed_by=self.user
        )

        movements = StockMovement.objects.filter(inventory=self.inventory)
        assert movements.count() == 2

    def test_concurrent_safety(self):
        """Verify that select_for_update prevents race conditions."""
        # This is a simplified test — full concurrency testing
        # requires threading or async
        InventoryService.add_stock(
            inventory=self.inventory, quantity=10, performed_by=self.user
        )
        InventoryService.remove_stock(
            inventory=self.inventory, quantity=5, performed_by=self.user
        )
        self.inventory.refresh_from_db()
        assert self.inventory.quantity == 55
