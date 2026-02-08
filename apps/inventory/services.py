# apps/inventory/services.py

import logging
from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Inventory, StockMovement

logger = logging.getLogger(__name__)


class InventoryService:
    """
    Service layer encapsulating inventory business logic.
    All stock modifications go through this service to ensure
    data integrity and proper audit trail.
    """

    @staticmethod
    @transaction.atomic
    def add_stock(
        inventory: Inventory,
        quantity: int,
        movement_type: str = StockMovement.MovementType.RECEIVED,
        reference: str = "",
        notes: str = "",
        performed_by=None,
    ) -> StockMovement:
        """
        Add stock to inventory.
        Uses select_for_update to prevent race conditions.
        """
        if quantity <= 0:
            raise ValidationError("Quantity must be a positive integer.")

        # Lock the inventory row for update
        inv = Inventory.objects.select_for_update().get(pk=inventory.pk)
        previous_qty = inv.quantity
        inv.quantity += quantity
        inv.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            inventory=inv,
            movement_type=movement_type,
            quantity=quantity,
            reference=reference,
            notes=notes,
            previous_quantity=previous_qty,
            new_quantity=inv.quantity,
            performed_by=performed_by,
        )

        logger.info(
            f"Stock added: +{quantity} to {inv.product.name} "
            f"({previous_qty} -> {inv.quantity}) by {performed_by}"
        )

        return movement

    @staticmethod
    @transaction.atomic
    def remove_stock(
        inventory: Inventory,
        quantity: int,
        movement_type: str = StockMovement.MovementType.SOLD,
        reference: str = "",
        notes: str = "",
        performed_by=None,
    ) -> StockMovement:
        """
        Remove stock from inventory.
        Raises ValidationError if insufficient stock.
        """
        if quantity <= 0:
            raise ValidationError("Quantity must be a positive integer.")

        inv = Inventory.objects.select_for_update().get(pk=inventory.pk)

        if inv.quantity < quantity:
            raise ValidationError(
                f"Insufficient stock. Available: {inv.quantity}, "
                f"requested: {quantity}."
            )

        previous_qty = inv.quantity
        inv.quantity -= quantity
        inv.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            inventory=inv,
            movement_type=movement_type,
            quantity=-quantity,  # Negative for removals
            reference=reference,
            notes=notes,
            previous_quantity=previous_qty,
            new_quantity=inv.quantity,
            performed_by=performed_by,
        )

        logger.info(
            f"Stock removed: -{quantity} from {inv.product.name} "
            f"({previous_qty} -> {inv.quantity}) by {performed_by}"
        )

        # Check for low stock alert
        if inv.is_low_stock:
            logger.warning(
                f"LOW STOCK ALERT: {inv.product.name} — "
                f"only {inv.quantity} units remaining "
                f"(threshold: {inv.low_stock_threshold})"
            )

        return movement

    @staticmethod
    @transaction.atomic
    def adjust_stock(
        inventory: Inventory,
        new_quantity: int,
        notes: str = "",
        performed_by=None,
    ) -> StockMovement:
        """
        Set stock to an exact quantity (manual adjustment/correction).
        """
        if new_quantity < 0:
            raise ValidationError("Quantity cannot be negative.")

        inv = Inventory.objects.select_for_update().get(pk=inventory.pk)
        previous_qty = inv.quantity
        difference = new_quantity - previous_qty
        inv.quantity = new_quantity
        inv.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            inventory=inv,
            movement_type=StockMovement.MovementType.ADJUSTED,
            quantity=difference,
            reference="manual_adjustment",
            notes=notes,
            previous_quantity=previous_qty,
            new_quantity=new_quantity,
            performed_by=performed_by,
        )

        logger.info(
            f"Stock adjusted: {inv.product.name} "
            f"({previous_qty} -> {new_quantity}) by {performed_by}"
        )

        return movement

    @staticmethod
    @transaction.atomic
    def reserve_stock(
        inventory: Inventory,
        quantity: int,
        reference: str = "",
        performed_by=None,
    ) -> StockMovement:
        """Reserve stock for a pending order."""
        if quantity <= 0:
            raise ValidationError("Quantity must be a positive integer.")

        inv = Inventory.objects.select_for_update().get(pk=inventory.pk)

        if inv.available_quantity < quantity:
            raise ValidationError(
                f"Insufficient available stock. Available: {inv.available_quantity}, "
                f"requested: {quantity}."
            )

        previous_qty = inv.reserved_quantity
        inv.reserved_quantity += quantity
        inv.save(update_fields=["reserved_quantity", "updated_at"])

        movement = StockMovement.objects.create(
            inventory=inv,
            movement_type=StockMovement.MovementType.RESERVED,
            quantity=-quantity,
            reference=reference,
            notes=f"Reserved {quantity} units",
            previous_quantity=inv.quantity,
            new_quantity=inv.quantity,
            performed_by=performed_by,
        )

        return movement
