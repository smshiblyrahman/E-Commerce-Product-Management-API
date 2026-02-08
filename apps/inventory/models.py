# apps/inventory/models.py

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from utils.models import TimeStampedModel


class Inventory(TimeStampedModel):
    """
    Tracks stock quantity for each product.
    One-to-one relationship with Product.
    """
    product = models.OneToOneField(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    quantity = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Current stock quantity.",
    )
    low_stock_threshold = models.PositiveIntegerField(
        default=10,
        help_text="Alert threshold — when quantity drops below this value.",
    )
    reserved_quantity = models.PositiveIntegerField(
        default=0,
        help_text="Quantity reserved for pending orders.",
    )

    class Meta:
        verbose_name = "Inventory"
        verbose_name_plural = "Inventories"
        indexes = [
            models.Index(fields=["quantity"]),
            models.Index(fields=["product"]),
        ]

    def __str__(self):
        return f"Inventory: {self.product.name} — {self.quantity} units"

    @property
    def available_quantity(self):
        """Stock available for new orders."""
        return max(0, self.quantity - self.reserved_quantity)

    @property
    def is_in_stock(self):
        return self.available_quantity > 0

    @property
    def is_low_stock(self):
        return 0 < self.available_quantity <= self.low_stock_threshold

    @property
    def stock_status(self):
        if self.available_quantity == 0:
            return "out_of_stock"
        if self.is_low_stock:
            return "low_stock"
        return "in_stock"


class StockMovement(TimeStampedModel):
    """
    Audit trail for all inventory changes.
    Every stock change is recorded with reason and reference.
    """

    class MovementType(models.TextChoices):
        RECEIVED = "received", "Stock Received"
        SOLD = "sold", "Sold"
        RETURNED = "returned", "Returned"
        ADJUSTED = "adjusted", "Manual Adjustment"
        DAMAGED = "damaged", "Damaged/Write-off"
        RESERVED = "reserved", "Reserved"
        RELEASED = "released", "Released from Reserve"

    inventory = models.ForeignKey(
        Inventory,
        on_delete=models.CASCADE,
        related_name="movements",
    )
    movement_type = models.CharField(
        max_length=20,
        choices=MovementType.choices,
        db_index=True,
    )
    quantity = models.IntegerField(
        help_text="Positive = added to stock, Negative = removed from stock."
    )
    reference = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Order ID, PO number, or other reference.",
    )
    notes = models.TextField(blank=True, default="")
    previous_quantity = models.PositiveIntegerField(
        help_text="Stock quantity before this movement."
    )
    new_quantity = models.PositiveIntegerField(
        help_text="Stock quantity after this movement."
    )
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )

    class Meta:
        verbose_name = "Stock Movement"
        verbose_name_plural = "Stock Movements"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["movement_type", "-created_at"]),
            models.Index(fields=["inventory", "-created_at"]),
        ]

    def __str__(self):
        return (
            f"{self.get_movement_type_display()}: "
            f"{self.quantity:+d} units — {self.inventory.product.name}"
        )
