# apps/inventory/admin.py

from django.contrib import admin
from .models import Inventory, StockMovement


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = [
        "product", "quantity", "reserved_quantity",
        "available_quantity", "stock_status", "low_stock_threshold",
    ]
    list_filter = ["quantity"]
    search_fields = ["product__name", "product__sku"]
    readonly_fields = ["created_at", "updated_at"]

    def available_quantity(self, obj):
        return obj.available_quantity

    def stock_status(self, obj):
        return obj.stock_status


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = [
        "inventory", "movement_type", "quantity",
        "previous_quantity", "new_quantity",
        "performed_by", "created_at",
    ]
    list_filter = ["movement_type", "created_at"]
    search_fields = ["inventory__product__name", "reference"]
    readonly_fields = [
        "inventory", "movement_type", "quantity", "reference",
        "previous_quantity", "new_quantity", "performed_by", "created_at",
    ]
    ordering = ["-created_at"]
