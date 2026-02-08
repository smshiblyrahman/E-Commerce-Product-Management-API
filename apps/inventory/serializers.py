# apps/inventory/serializers.py

from rest_framework import serializers
from .models import Inventory, StockMovement


class InventorySerializer(serializers.ModelSerializer):
    """Full inventory details for a product."""
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    available_quantity = serializers.ReadOnlyField()
    is_in_stock = serializers.ReadOnlyField()
    is_low_stock = serializers.ReadOnlyField()
    stock_status = serializers.ReadOnlyField()

    class Meta:
        model = Inventory
        fields = [
            "id", "product", "product_name", "product_sku",
            "quantity", "reserved_quantity", "available_quantity",
            "low_stock_threshold",
            "is_in_stock", "is_low_stock", "stock_status",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "product", "quantity", "reserved_quantity",
            "created_at", "updated_at",
        ]


class InventoryUpdateSerializer(serializers.Serializer):
    """Serializer for updating inventory threshold."""
    low_stock_threshold = serializers.IntegerField(min_value=0)


class StockMovementSerializer(serializers.ModelSerializer):
    """Read-only serializer for stock movement history."""
    product_name = serializers.CharField(
        source="inventory.product.name", read_only=True
    )
    product_sku = serializers.CharField(
        source="inventory.product.sku", read_only=True
    )
    performed_by_email = serializers.CharField(
        source="performed_by.email", read_only=True, default=None
    )
    movement_type_display = serializers.CharField(
        source="get_movement_type_display", read_only=True
    )

    class Meta:
        model = StockMovement
        fields = [
            "id", "product_name", "product_sku",
            "movement_type", "movement_type_display",
            "quantity", "reference", "notes",
            "previous_quantity", "new_quantity",
            "performed_by_email", "created_at",
        ]


class AddStockSerializer(serializers.Serializer):
    """Input serializer for adding stock."""
    quantity = serializers.IntegerField(min_value=1)
    reference = serializers.CharField(max_length=255, required=False, default="")
    notes = serializers.CharField(required=False, default="")


class RemoveStockSerializer(serializers.Serializer):
    """Input serializer for removing stock."""
    quantity = serializers.IntegerField(min_value=1)
    movement_type = serializers.ChoiceField(
        choices=[
            ("sold", "Sold"),
            ("damaged", "Damaged"),
        ],
        default="sold",
    )
    reference = serializers.CharField(max_length=255, required=False, default="")
    notes = serializers.CharField(required=False, default="")


class AdjustStockSerializer(serializers.Serializer):
    """Input serializer for manual stock adjustment."""
    new_quantity = serializers.IntegerField(min_value=0)
    notes = serializers.CharField(required=False, default="")
